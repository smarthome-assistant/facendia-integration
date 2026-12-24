"""Abfrage des Facendia-Dienstes alle 30 Sekunden."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import (
    FacendiaAuthError,
    FacendiaClient,
    FacendiaError,
    FacendiaNotFoundError,
)
from .const import DOMAIN, LIST_ID, SCAN_INTERVAL_SECONDS

_LOGGER = logging.getLogger(__name__)
# Für den Zustand des Kalenders (nächste Mahlzeit); andere Zeiträume fragt der Kalender selbst ab.
PLAN_DAYS_AHEAD = 13


@dataclass
class ListData:
    """Eine Einkaufsliste mit ihren Einträgen."""

    info: dict[str, Any]
    items: list[dict[str, Any]]


class FacendiaCoordinator(DataUpdateCoordinator[dict[str, ListData]]):
    """Hält alle Listen des Dienstes, Schlüssel ist die Listen-ID."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, client: FacendiaClient) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(seconds=SCAN_INTERVAL_SECONDS),
        )
        self.client = client
        # Aufgaben und Essensplan (ab heute) neben den Listen in ``data``; ältere Dienste kennen sie nicht.
        self.todos: list[dict[str, Any]] = []
        self.plan: list[dict[str, Any]] = []

    async def _items_or_none(self, list_id: str) -> list[dict[str, Any]] | None:
        try:
            return await self.client.items(list_id)
        except FacendiaNotFoundError:
            # Liste wurde zwischen den beiden Abfragen gelöscht.
            return None

    async def _todos(self) -> list[dict[str, Any]]:
        try:
            return await self.client.todos()
        except FacendiaNotFoundError:
            return []

    async def _plan(self) -> list[dict[str, Any]]:
        today = dt_util.now().date()
        try:
            return await self.client.meal_plan(today, today + timedelta(days=PLAN_DAYS_AHEAD))
        except FacendiaNotFoundError:
            return []

    async def _async_update_data(self) -> dict[str, ListData]:
        try:
            lists = await self.client.lists()
            all_items = await asyncio.gather(
                *(self._items_or_none(str(entry[LIST_ID])) for entry in lists)
            )
            self.todos, self.plan = await asyncio.gather(self._todos(), self._plan())
        except FacendiaAuthError as err:
            raise ConfigEntryAuthFailed("Der Facendia-Dienst lehnt den Token ab") from err
        except FacendiaError as err:
            raise UpdateFailed(f"Facendia-Dienst nicht erreichbar: {err}") from err
        return {
            str(info[LIST_ID]): ListData(info=info, items=items)
            for info, items in zip(lists, all_items)
            if items is not None
        }
