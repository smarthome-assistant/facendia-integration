"""Weiterleitung ``/api/facendia/<pfad>`` -> Dienst ``/api/v1/<pfad>``.

Die Handy-App erreicht den Dienst so über die normale (externe) Home-Assistant-Adresse.
Anmeldung: Home-Assistant-Token (``requires_auth = True``). Der Token des Dienstes
verlässt Home Assistant nicht; die Ansicht setzt ihn selbst, dazu den Anmeldenamen des
angemeldeten Benutzers (Kopf ``X-Facendia-Ha-User``): Trennt das Add-on Gesundheitsdaten nach
Person, ordnet der Dienst sie darüber zu.
"""

from __future__ import annotations

from aiohttp import web

from homeassistant.components.http import HomeAssistantView
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant

from .api import FacendiaConnectionError
from .const import DOMAIN, MAX_PROXY_BODY, PROXY_NAME, PROXY_URL
from .helpers import is_safe_path, login_name


def _error(status: int, code: str, message: str) -> web.Response:
    return web.json_response({"error": code, "message": message}, status=status)


class FacendiaProxyView(HomeAssistantView):
    """Reicht Anfragen angemeldeter Home-Assistant-Nutzer an den Dienst weiter."""

    url = PROXY_URL
    name = PROXY_NAME
    requires_auth = True

    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass

    async def _forward(self, request: web.Request, path: str) -> web.Response:
        entries = [
            entry
            for entry in self._hass.config_entries.async_entries(DOMAIN)
            if entry.state is ConfigEntryState.LOADED
        ]
        if not entries:
            return _error(503, "not_ready", "Die Facendia-Integration ist nicht geladen.")
        if not is_safe_path(path):
            return _error(404, "not_found", "Unbekannter Pfad.")
        if (request.content_length or 0) > MAX_PROXY_BODY:
            return _error(413, "too_large", "Die Anfrage ist zu groß.")
        body = await request.read() if request.can_read_body else None
        if body and len(body) > MAX_PROXY_BODY:
            return _error(413, "too_large", "Die Anfrage ist zu groß.")
        try:
            result = await entries[0].runtime_data.client.forward(
                request.method,
                path,
                request.query_string,
                body,
                request.headers.get("Content-Type"),
                login_name(request.get("hass_user")),
            )
        except FacendiaConnectionError:
            return _error(502, "bad_gateway", "Der Facendia-Dienst ist nicht erreichbar.")
        if result.status == 401:
            # Der interne Dienst-Token stimmt nicht - kein Fehler des Aufrufers.
            return _error(502, "service_token", "Der Token der Integration ist ungültig.")
        return web.Response(
            status=result.status, body=result.body, content_type=result.content_type
        )

    async def get(self, request: web.Request, path: str) -> web.Response:
        return await self._forward(request, path)

    async def post(self, request: web.Request, path: str) -> web.Response:
        return await self._forward(request, path)

    async def patch(self, request: web.Request, path: str) -> web.Response:
        return await self._forward(request, path)

    async def delete(self, request: web.Request, path: str) -> web.Response:
        return await self._forward(request, path)
