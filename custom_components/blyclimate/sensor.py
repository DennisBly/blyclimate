import logging
import math

from homeassistant.core import callback
from homeassistant.components.sensor import (
    SensorEntity,
    SensorDeviceClass,
    SensorStateClass,
)
from homeassistant.const import UnitOfTemperature
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.helpers.device_registry import DeviceInfo

from .const import (
    DOMAIN,
    SENSOR_KIND_ABSOLUTE_HUMIDITY,
    SENSOR_KIND_DEW_POINT,
)

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass, entry, async_add_entities):

    coordinator = hass.data[DOMAIN][entry.entry_id]

    known_entities = set()

    @callback
    def add_new_entities():

        new_entities = []

        for device_id, device in coordinator.data.items():

            for kind in (
                SENSOR_KIND_ABSOLUTE_HUMIDITY,
                SENSOR_KIND_DEW_POINT,
            ):

                unique_id = f"{device_id}_{kind}"

                if unique_id in known_entities:
                    continue

                new_entities.append(
                    BlyClimateSensor(
                        coordinator,
                        device_id,
                        kind,
                    )
                )

                known_entities.add(unique_id)

        if new_entities:
            async_add_entities(new_entities)

    add_new_entities()

    entry.async_on_unload(
        coordinator.async_add_listener(add_new_entities)
    )


class BlyClimateSensor(CoordinatorEntity, SensorEntity):

    def __init__(self, coordinator, device_id, kind):

        super().__init__(coordinator)

        self.device_id = device_id
        self.kind = kind

        self._attr_unique_id = f"{device_id}_{kind}"

        self._attr_has_entity_name = True

        # -------------------------------------------------
        # EIGENES BLYCLIMATE-GERÄT
        # -------------------------------------------------

        device_registry = dr.async_get(coordinator.hass)

        original_device = device_registry.devices.get(device_id)

        if original_device is not None:

            device_name = (
                original_device.name_by_user
                or original_device.name
                or "Unbekanntes Gerät"
            )

        else:

            device_name = "Unbekanntes Gerät"

        self._attr_device_info = DeviceInfo(
            identifiers={
                (DOMAIN, device_id)
            },
            name=f"{device_name} (BlyClimate)",
        )

    # -------------------------------------------------
    # RAUMZUORDNUNG ÜBERNEHMEN
    # -------------------------------------------------

    async def async_added_to_hass(self):

        await super().async_added_to_hass()

        device_registry = dr.async_get(self.hass)

        original_device = device_registry.devices.get(
            self.device_id
        )

        if original_device is None:
            return

        if original_device.area_id is None:
            return

        own_device = self.device_entry

        if own_device is None:
            return

        if own_device.area_id != original_device.area_id:

            device_registry.async_update_device(
                own_device.id,
                area_id=original_device.area_id,
            )

    # -------------------------------------------------
    # SENSORNAMEN
    # -------------------------------------------------

    @property
    def name(self):

        if self.kind == SENSOR_KIND_ABSOLUTE_HUMIDITY:
            return "Absolute Luftfeuchtigkeit"

        if self.kind == SENSOR_KIND_DEW_POINT:
            return "Taupunkt"

        return None

    # -------------------------------------------------
    # VERFÜGBARKEIT
    # -------------------------------------------------

    @property
    def available(self):

        return (
            super().available
            and self.device_id in self.coordinator.data
            and self._source_values() is not None
        )

    # -------------------------------------------------
    # QUELLSENSOREN
    # -------------------------------------------------

    def _source_values(self):

        device = self.coordinator.data.get(self.device_id)

        if not device:
            return None

        temperature = self.hass.states.get(
            device["temperature"]
        )

        humidity = self.hass.states.get(
            device["humidity"]
        )

        if temperature is None or humidity is None:
            return None

        try:

            t = float(temperature.state)
            rh = float(humidity.state)

        except (ValueError, TypeError):

            return None

        if not math.isfinite(t) or not math.isfinite(rh):
            return None

        if t <= -273.15 or not 0 < rh <= 100:
            return None

        if abs(t + 243.12) < 0.001:
            return None

        return t, rh

    # -------------------------------------------------
    # SENSOR-KONFIGURATION
    # -------------------------------------------------

    @property
    def native_unit_of_measurement(self):

        if self.kind == SENSOR_KIND_ABSOLUTE_HUMIDITY:
            return "g/m³"

        if self.kind == SENSOR_KIND_DEW_POINT:
            return UnitOfTemperature.CELSIUS

        return None

    @property
    def device_class(self):

        if self.kind == SENSOR_KIND_DEW_POINT:
            return SensorDeviceClass.TEMPERATURE

        return None

    @property
    def state_class(self):

        return SensorStateClass.MEASUREMENT

    @property
    def icon(self):

        if self.kind == SENSOR_KIND_ABSOLUTE_HUMIDITY:
            return "mdi:water-percent"

        if self.kind == SENSOR_KIND_DEW_POINT:
            return "mdi:thermometer-water"

        return None

    @property
    def suggested_display_precision(self):

        return 1

    # -------------------------------------------------
    # BERECHNUNGEN
    # -------------------------------------------------

    @property
    def native_value(self):

        values = self._source_values()

        if values is None:
            return None

        t, rh = values

        try:

            # Sättigungsdampfdruck nach Magnus
            saturation_pressure = (
                6.112
                * math.exp(
                    (17.62 * t) / (243.12 + t)
                )
            )

            # Tatsächlicher Wasserdampfdruck
            actual_pressure = (
                saturation_pressure * rh / 100
            )

            # Absolute Luftfeuchtigkeit in g/m³
            absolute_humidity = (
                216.7
                * actual_pressure
                / (273.15 + t)
            )

            # Taupunkt nach Magnus
            a = 17.62
            b = 243.12

            gamma = (
                math.log(rh / 100)
                + (a * t) / (b + t)
            )

            dew_point = (
                b * gamma / (a - gamma)
            )

            if self.kind == SENSOR_KIND_ABSOLUTE_HUMIDITY:

                value = absolute_humidity

            elif self.kind == SENSOR_KIND_DEW_POINT:

                value = dew_point

            else:

                return None

            if not math.isfinite(value):
                return None

            return round(value, 1)

        except (ValueError, ZeroDivisionError, OverflowError):

            return None