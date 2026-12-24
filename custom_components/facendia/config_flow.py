"""Einrichtung der Facendia-Integration: Adresse des Dienstes und Token."""

from __future__ import annotations

from collections.abc import Mapping
import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import FacendiaAuthError, FacendiaClient, FacendiaConnectionError, FacendiaError
from .const import CONF_TOKEN, CONF_URL, DEFAULT_URL, DOMAIN
from .helpers import InvalidUrl, normalize_base_url

_LOGGER = logging.getLogger(__name__)

_TOKEN_SELECTOR = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))
_URL_SELECTOR = TextSelector(TextSelectorConfig(type=TextSelectorType.URL))


class FacendiaConfigFlow(ConfigFlow, domain=DOMAIN):
    """Fragt Adresse und Token ab und prüft beides gegen den Dienst."""

    VERSION = 1

    async def _check(self, url: str, token: str) -> dict[str, str]:
        """Prüft die Verbindung; liefert Fehler für das Formular (leer = in Ordnung)."""
        client = FacendiaClient(async_get_clientsession(self.hass), url, token)
        try:
            await client.ping()
            await client.lists()
        except FacendiaAuthError:
            return {"base": "invalid_auth"}
        except FacendiaConnectionError:
            return {"base": "cannot_connect"}
        except FacendiaError:
            return {"base": "cannot_connect"}
        except Exception:  # noqa: BLE001
            _LOGGER.exception("Unerwarteter Fehler bei der Einrichtung")
            return {"base": "unknown"}
        return {}

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            token = user_input[CONF_TOKEN].strip()
            try:
                url = normalize_base_url(user_input[CONF_URL])
            except InvalidUrl:
                errors[CONF_URL] = "invalid_url"
            else:
                errors = await self._check(url, token)
                if not errors:
                    await self.async_set_unique_id(url)
                    self._abort_if_unique_id_configured()
                    return self.async_create_entry(
                        title="Facendia", data={CONF_URL: url, CONF_TOKEN: token}
                    )
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_URL, default=(user_input or {}).get(CONF_URL, DEFAULT_URL)
                ): _URL_SELECTOR,
                vol.Required(CONF_TOKEN): _TOKEN_SELECTOR,
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """Der Dienst hat den gespeicherten Token abgelehnt."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        entry = self._get_reauth_entry()
        if user_input is not None:
            token = user_input[CONF_TOKEN].strip()
            errors = await self._check(entry.data[CONF_URL], token)
            if not errors:
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_TOKEN: token}
                )
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Required(CONF_TOKEN): _TOKEN_SELECTOR}),
            errors=errors,
        )
