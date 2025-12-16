"""Sensors for Factor Energia."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import FactorEnergiaCoordinatorData, build_device_info
from .const import DOMAIN


INVOICE_COUNT_DESCRIPTION = SensorEntityDescription(
    key="invoice_count",
    name="Factor Energia Invoice Count",
    icon="mdi:file-document",
)


@dataclass
class FactorEnergiaSensorEntityData:
    cups: str
    description: SensorEntityDescription


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    data = hass.data[DOMAIN][entry.entry_id]
    coordinator = data["coordinator"]

    entities: list[SensorEntity] = []
    for point in coordinator.data.cups:
        cups_id = point.get("CUPS")
        if not cups_id:
            continue
        entities.append(
            FactorEnergiaInvoiceCountSensor(
                coordinator=coordinator,
                entry_id=entry.entry_id,
                cups=cups_id,
            )
        )

    async_add_entities(entities)


class FactorEnergiaInvoiceCountSensor(CoordinatorEntity[FactorEnergiaCoordinatorData], SensorEntity):
    """Shows the number of invoices for a CUPS."""

    entity_description = INVOICE_COUNT_DESCRIPTION

    def __init__(self, coordinator, entry_id: str, cups: str) -> None:
        super().__init__(coordinator)
        self._cups = cups
        self._attr_unique_id = f"{entry_id}_{cups}_invoice_count"
        self._attr_name = f"{cups} invoices"
        self._attr_device_info = build_device_info(coordinator.config_entry)

    @property
    def native_value(self) -> int:
        invoices = self.coordinator.data.invoices.get(self._cups)
        if invoices is None:
            return 0
        return len(invoices)