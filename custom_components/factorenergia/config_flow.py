"""Config flow for Factor Energia."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME, CONF_VERIFY_SSL
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import FactorEnergiaApi, FactorEnergiaAuthError, FactorEnergiaError
from .const import (
    CONF_MARCA,
    CONF_RECAPTCHA_TOKEN,
    CONF_UPDATE_INTERVAL,
    DEFAULT_BRAND,
    DEFAULT_UPDATE_INTERVAL,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)


class FactorEnergiaConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Factor Energia."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            # Validate and attempt login
            username = user_input[CONF_USERNAME]
            password = user_input[CONF_PASSWORD]
            marca = user_input.get(CONF_MARCA, DEFAULT_BRAND)
            recaptcha_token = user_input.get(CONF_RECAPTCHA_TOKEN)
            verify_ssl = user_input.get(CONF_VERIFY_SSL, True)

            await self.async_set_unique_id(f"{DOMAIN}_{username}")
            self._abort_if_unique_id_configured()

            session = async_get_clientsession(self.hass, verify_ssl=verify_ssl)
            api = FactorEnergiaApi(
                session=session,
                username=username,
                password=password,
                marca=marca,
                recaptcha_token=recaptcha_token,
            )

            try:
                await api.ensure_authenticated()
            except FactorEnergiaAuthError:
                errors["base"] = "invalid_auth"
            except FactorEnergiaError:
                errors["base"] = "cannot_connect"
            except Exception:  # pragma: no cover
                _LOGGER.exception("Unexpected error validating credentials")
                errors["base"] = "unknown"
            else:
                data = {
                    CONF_USERNAME: username,
                    CONF_PASSWORD: password,
                    CONF_MARCA: marca,
                    CONF_RECAPTCHA_TOKEN: recaptcha_token,
                    CONF_VERIFY_SSL: verify_ssl,
                    CONF_UPDATE_INTERVAL: user_input.get(CONF_UPDATE_INTERVAL, DEFAULT_UPDATE_INTERVAL),
                }
                return self.async_create_entry(title="Factor Energia", data=data)

        schema = vol.Schema(
            {
                vol.Required(CONF_USERNAME): str,
                vol.Required(CONF_PASSWORD): str,
                vol.Optional(CONF_MARCA, default=DEFAULT_BRAND): str,
                vol.Optional(CONF_RECAPTCHA_TOKEN): str,
                vol.Optional(CONF_VERIFY_SSL, default=True): bool,
                vol.Optional(CONF_UPDATE_INTERVAL, default=DEFAULT_UPDATE_INTERVAL): int,
            }
        )

        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)