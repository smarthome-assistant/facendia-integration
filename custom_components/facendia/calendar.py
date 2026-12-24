"""Essensplan als Kalender (nur lesen); geplant wird in der App oder der Weboberfläche."""

from __future__ import annotations

from datetime import datetime, timedelta

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .api import FacendiaError
from .const import DOMAIN
from .coordinator import FacendiaCoordinator
from .helpers import plan_events


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities) -> None:
    """Legt den Kalender an."""
    async_add_entities([FacendiaMealPlan(entry.runtime_data.coordinator, entry)])


def _events(entries: list[dict]) -> list[CalendarEvent]:
    return [
        CalendarEvent(
            start=e["day"], end=e["day"] + timedelta(days=1), summary=e["summary"], description=e["description"], uid=e["uid"]
        )
        for e in plan_events(entries)
    ]


class FacendiaMealPlan(CoordinatorEntity[FacendiaCoordinator], CalendarEntity):
    """Je geplanter Mahlzeit ein ganztägiger Termin."""

    _attr_name = "Facendia Essensplan"
    _attr_icon = "mdi:silverware-fork-knife"

    def __init__(self, coordinator: FacendiaCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_essensplan"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)}, name="Facendia", entry_type=DeviceEntryType.SERVICE
        )

    @property
    def event(self) -> CalendarEvent | None:
        """Nächste Mahlzeit ab heute."""
        today = dt_util.now().date()
        return next((e for e in _events(self.coordinator.plan) if e.start >= today), None)

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        first = dt_util.as_local(start_date).date()
        last = dt_util.as_local(end_date).date()
        try:
            return _events(await self.coordinator.client.meal_plan(first, last))
        except FacendiaError as err:
            raise HomeAssistantError(f"Essensplan nicht erreichbar: {err}") from err
