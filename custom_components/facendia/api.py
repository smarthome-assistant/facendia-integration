"""Client für den Facendia-Dienst (nur aiohttp, ohne Home-Assistant-Importe)."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

import aiohttp

from .const import HEADER_HA_USER, MAX_PLAN_DAYS, REQUEST_TIMEOUT_SECONDS, SERVICE_NAME
from .helpers import service_url


class FacendiaError(Exception):
    """Allgemeiner Fehler im Gespräch mit dem Dienst."""


class FacendiaConnectionError(FacendiaError):
    """Dienst nicht erreichbar oder Antwort unbrauchbar."""


class FacendiaAuthError(FacendiaError):
    """Der Dienst lehnt den Token ab."""


class FacendiaNotFoundError(FacendiaError):
    """Liste oder Eintrag gibt es nicht (mehr)."""


@dataclass(frozen=True)
class ProxyResult:
    status: int
    body: bytes
    content_type: str


class FacendiaClient:
    def __init__(self, session: aiohttp.ClientSession, base_url: str, token: str) -> None:
        self._session = session
        self._base_url = base_url
        self._auth = {"Authorization": f"Bearer {token}"}
        self._timeout = aiohttp.ClientTimeout(total=REQUEST_TIMEOUT_SECONDS)

    async def _request(
        self, method: str, path: str, json: Any = None, auth: bool = True, params: dict[str, str] | None = None
    ) -> Any:
        try:
            async with self._session.request(
                method,
                service_url(self._base_url, path),
                json=json,
                params=params,
                headers=self._auth if auth else None,
                timeout=self._timeout,
            ) as response:
                if response.status == 401:
                    raise FacendiaAuthError("Token abgelehnt")
                if response.status == 404:
                    raise FacendiaNotFoundError(path)
                if response.status >= 400:
                    raise FacendiaError(f"HTTP {response.status} bei {method} {path}")
                if response.status == 204:
                    return None
                return await response.json()
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as err:
            raise FacendiaConnectionError(str(err) or type(err).__name__) from err

    async def ping(self) -> dict[str, Any]:
        """Prüft ohne Token, ob unter der Adresse ein Facendia-Dienst antwortet."""
        try:
            info = await self._request("GET", "ping", auth=False)
        except FacendiaConnectionError:
            raise
        except FacendiaError as err:
            raise FacendiaConnectionError(str(err)) from err
        if not isinstance(info, dict) or info.get("name") != SERVICE_NAME:
            raise FacendiaConnectionError("Antwort stammt nicht von einem Facendia-Dienst")
        return info

    async def lists(self) -> list[dict[str, Any]]:
        return (await self._request("GET", "lists"))["lists"]

    async def items(self, list_id: str) -> list[dict[str, Any]]:
        return (await self._request("GET", f"lists/{list_id}/items"))["items"]

    async def add_item(self, list_id: str, fields: dict[str, Any]) -> dict[str, Any]:
        return await self._request("POST", f"lists/{list_id}/items", json=fields)

    async def update_item(self, item_id: str, fields: dict[str, Any]) -> dict[str, Any]:
        return await self._request("PATCH", f"items/{item_id}", json=fields)

    async def delete_item(self, item_id: str) -> None:
        await self._request("DELETE", f"items/{item_id}")

    async def todos(self) -> list[dict[str, Any]]:
        return (await self._request("GET", "todos"))["todos"]

    async def add_todo(self, fields: dict[str, Any]) -> dict[str, Any]:
        return await self._request("POST", "todos", json=fields)

    async def update_todo(self, todo_id: str, fields: dict[str, Any]) -> dict[str, Any]:
        return await self._request("PATCH", f"todos/{todo_id}", json=fields)

    async def delete_todo(self, todo_id: str) -> None:
        await self._request("DELETE", f"todos/{todo_id}")

    async def meal_plan(self, first: date, last: date) -> list[dict[str, Any]]:
        """Essensplan von ``first`` bis ``last`` (einschließlich), in Abschnitten von höchstens 31 Tagen."""
        entries: list[dict[str, Any]] = []
        while first <= last:
            end = min(last, first + timedelta(days=MAX_PLAN_DAYS - 1))
            span = {"from": first.isoformat(), "to": end.isoformat()}
            entries += (await self._request("GET", "meal_plan", params=span))["entries"]
            first = end + timedelta(days=1)
        return entries

    async def ki_info(self, user: str) -> dict[str, Any]:
        """Anleitung und freigegebene Datenarten dieses Home-Assistant-Benutzers (KI-Zugriff)."""
        return await self._ki("ki", user)

    async def ki_data(self, user: str, kind: str, first: str, last: str) -> dict[str, Any]:
        """Aufzeichnungen einer freigegebenen Datenart."""
        return await self._ki("ki/data", user, {"kind": kind, "from": first, "to": last})

    async def _ki(self, path: str, user: str, params: dict[str, str] | None = None) -> dict[str, Any]:
        """Wie ``_request``, aber mit Benutzer und mit der verständlichen Meldung des Dienstes im Fehler."""
        try:
            async with self._session.get(
                service_url(self._base_url, path),
                params=params,
                headers={**self._auth, HEADER_HA_USER: user},
                timeout=self._timeout,
            ) as response:
                if response.status == 404:
                    raise FacendiaNotFoundError("Der KI-Zugriff braucht das Facendia-Add-on ab Version 0.12.1.")
                body = await response.json()
                if response.status >= 400:
                    raise FacendiaError(str(body.get("message") or f"Fehler {response.status}"))
                return body
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as err:
            raise FacendiaConnectionError("Das Facendia-Add-on ist nicht erreichbar.") from err

    async def forward(
        self,
        method: str,
        path: str,
        query_string: str = "",
        body: bytes | None = None,
        content_type: str | None = None,
        ha_user: str | None = None,
    ) -> ProxyResult:
        """Reicht eine Anfrage unverändert an ``/api/v1/<pfad>`` weiter (Weiterleitung).

        Der Aufrufer hat sich bereits bei Home Assistant angemeldet; hier wird der
        interne Dienst-Token gesetzt und dazu sein Anmeldename (``ha_user``), damit der Dienst
        Gesundheitsdaten der richtigen Person zuordnet. Kopfzeilen des Aufrufers gehen nicht
        weiter. ``ValueError`` bei unsicherem Pfad.
        """
        url = service_url(self._base_url, path)
        if query_string:
            url = f"{url}?{query_string}"
        headers = dict(self._auth)
        if body and content_type:
            headers["Content-Type"] = content_type
        if ha_user:
            headers[HEADER_HA_USER] = ha_user
        try:
            async with self._session.request(
                method, url, data=body or None, headers=headers, timeout=self._timeout
            ) as response:
                return ProxyResult(
                    status=response.status,
                    body=await response.read(),
                    content_type=response.content_type or "application/octet-stream",
                )
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise FacendiaConnectionError(str(err) or type(err).__name__) from err
