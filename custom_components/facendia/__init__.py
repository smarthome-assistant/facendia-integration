"""Facendia-Integration: To-do-Listen, Essensplan, Weiterleitung /api/facendia/… und Lesezugriff für KI-Assistenten."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import llm
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import FacendiaClient
from .const import CONF_TOKEN, CONF_URL, DOMAIN
from .coordinator import FacendiaCoordinator
from .http_view import FacendiaProxyView
from .ki_api import FacendiaAPI

PLATFORMS: list[Platform] = [Platform.CALENDAR, Platform.TODO]

_VIEW_REGISTERED = f"{DOMAIN}_view_registered"


@dataclass
class FacendiaData:
    """Laufzeitdaten eines Konfigurationseintrags."""

    client: FacendiaClient
    coordinator: FacendiaCoordinator


FacendiaConfigEntry = ConfigEntry[FacendiaData]


async def async_setup_entry(hass: HomeAssistant, entry: FacendiaConfigEntry) -> bool:
    """Richtet den Eintrag ein: Client, Abfrage, Entitäten, Weiterleitung."""
    client = FacendiaClient(
        async_get_clientsession(hass), entry.data[CONF_URL], entry.data[CONF_TOKEN]
    )
    coordinator = FacendiaCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = FacendiaData(client=client, coordinator=coordinator)

    # Ansichten lassen sich nicht wieder abmelden; deshalb nur einmal anmelden.
    # Ohne geladenen Eintrag antwortet die Ansicht mit 503.
    if not hass.data.get(_VIEW_REGISTERED):
        hass.http.register_view(FacendiaProxyView(hass))
        hass.data[_VIEW_REGISTERED] = True

    entry.async_on_unload(llm.async_register_api(hass, FacendiaAPI(hass, client)))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: FacendiaConfigEntry) -> bool:
    """Entlädt den Eintrag."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
