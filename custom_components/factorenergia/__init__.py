"""Factor Energia integration for Home Assistant."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import timedelta
import logging
import os
from pathlib import Path
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME, CONF_VERIFY_SSL
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.device_registry import DeviceEntryType
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.service import async_register_admin_service
from homeassistant.helpers.update_coordinator import ( 
    DataUpdateCoordinator,
    UpdateFailed,
)

from .api import FactorEnergiaApi, FactorEnergiaAuthError, FactorEnergiaError
from .const import ( 
    CONF_MARCA,
    CONF_RECAPTCHA_TOKEN,
    CONF_UPDATE_INTERVAL,
    DEFAULT_BRAND,
    DEFAULT_UPDATE_INTERVAL,
    DOMAIN,
    INVOICE_SERVICE,
    PLATFORMS,
)

_LOGGER = logging.getLogger(__name__)


@dataclass
class FactorEnergiaCoordinatorData:
    """Container for coordinator data."""

    cups: list[dict[str, Any]]
    invoices: dict[str, list[dict[str, Any]]]


async def async_setup(hass: HomeAssistant, config: dict) -> bool:  # pragma: no cover
    """Set up via configuration.yaml (not supported)."""

    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Factor Energia from a config entry."""

    session = async_get_clientsession(hass, verify_ssl=entry.data.get(CONF_VERIFY_SSL, True))
    api = FactorEnergiaApi(
        session=session,
        username=entry.data[CONF_USERNAME],
        password=entry.data[CONF_PASSWORD],
        marca=entry.data.get(CONF_MARCA, DEFAULT_BRAND),
        recaptcha_token=entry.data.get(CONF_RECAPTCHA_TOKEN),
    )

    update_interval = timedelta(seconds=entry.data.get(CONF_UPDATE_INTERVAL, DEFAULT_UPDATE_INTERVAL))

    async def async_update_data() -> FactorEnergiaCoordinatorData:
        try:
            await api.ensure_authenticated()
            cups = await api.async_get_cups()
            invoices: dict[str, list[dict[str, Any]]] = {}
            for point in cups:
                cups_id = point.get("CUPS")
                nif = point.get("NIF")
                if not cups_id or not nif:
                    continue
                invoices[cups_id] = await api.async_get_invoices(cups_id, nif)
            return FactorEnergiaCoordinatorData(cups=cups, invoices=invoices)
        except FactorEnergiaAuthError as err:
            raise ConfigEntryAuthFailed from err
        except FactorEnergiaError as err:
            raise UpdateFailed(str(err)) from err
        except Exception as err:  # pragma: no cover - safeguard
            raise UpdateFailed(f"Unexpected error: {err}") from err

    coordinator = DataUpdateCoordinator[
        FactorEnergiaCoordinatorData
    ](
        hass,
        _LOGGER,
        name=DOMAIN,
        update_method=async_update_data,
        update_interval=update_interval,
    )

    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = {
        "api": api,
        "coordinator": coordinator,
    }

    async def handle_download_invoice(call):
        pdf_name = call.data.get("pdf_name")
        target_entry_id = call.data.get("entry_id", entry.entry_id)
        entry_data = hass.data.get(DOMAIN, {}).get(target_entry_id)
        if not entry_data:
            raise ValueError("Config entry not found")
        api_client: FactorEnergiaApi = entry_data["api"]
        content = await api_client.async_download_invoice(pdf_name)

        def _write_file() -> str:
            target_dir = Path(hass.config.path("www", DOMAIN))
            target_dir.mkdir(parents=True, exist_ok=True)
            target_file = target_dir / pdf_name
            with open(target_file, "wb") as f:
                f.write(content)
            return str(target_file)

        saved_path = await hass.async_add_executor_job(_write_file)
        _LOGGER.info("Downloaded invoice %s -> %s (%s bytes)", pdf_name, saved_path, len(content))

    # Register admin-only service for security
    async_register_admin_service(
        hass,
        DOMAIN,
        INVOICE_SERVICE,
        handle_download_invoice,
    )

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""

    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)

    return unload_ok


def build_device_info(entry: ConfigEntry) -> DeviceInfo:
    """Build a generic device info for sensors."""

    return DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        name="Factor Energia",
        manufacturer="Factor Energia",
        entry_type=DeviceEntryType.SERVICE,
        configuration_url="https://customerservices.factorenergia.com/",
    )