import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback, Event
from homeassistant.const import EVENT_STATE_CHANGED
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

PLATFORMS = ["sensor"]


class BlyClimateCoordinator(DataUpdateCoordinator):

    def __init__(self, hass: HomeAssistant):

        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_method=self._async_update_data,
        )

        self.hass = hass

    async def _async_update_data(self):

        device_registry = dr.async_get(self.hass)
        entity_registry = er.async_get(self.hass)

        result = {}

        for device in device_registry.devices.values():

            device_entities = er.async_entries_for_device(
                entity_registry,
                device.id
            )

            temperature = []
            humidity = []

            for entity in device_entities:

                if entity.domain != "sensor":
                    continue

                # Eigene berechnete Sensoren ignorieren
                if entity.platform == DOMAIN:
                    continue

                # Deaktivierte Entities ignorieren
                if entity.disabled_by is not None:
                    continue

                state = self.hass.states.get(entity.entity_id)

                if state is None:
                    continue

                # Sensoren ohne gültigen Zustand ignorieren
                if state.state in ("unknown", "unavailable"):
                    continue

                device_class = state.attributes.get("device_class")

                if device_class == "temperature":
                    temperature.append(entity.entity_id)

                elif device_class == "humidity":
                    humidity.append(entity.entity_id)

            # Nur eindeutige Sensorpaare verwenden
            if len(temperature) != 1 or len(humidity) != 1:

                _LOGGER.debug(
                    "BlyClimate: Gerät %s übersprungen. "
                    "Temperatursensoren: %s, "
                    "Luftfeuchtigkeitssensoren: %s",
                    device.name,
                    temperature,
                    humidity
                )

                continue

            device_name = (
                device.name_by_user
                or device.name
                or device.id
            )

            result[device.id] = {
                "name": device_name,
                "temperature": temperature[0],
                "humidity": humidity[0],
            }

        _LOGGER.info(
            "BlyClimate: %s passende Geräte gefunden.",
            len(result)
        )

        _LOGGER.debug(
            "BlyClimate: Erkannte Sensorpaare: %s",
            result
        )

        return result


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
):

    coordinator = BlyClimateCoordinator(hass)

    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = coordinator

    # -------------------------------------------------
    # ENTITY-REGISTRY-ÄNDERUNGEN
    # -------------------------------------------------

    @callback
    def entity_registry_changed(event: Event):

        _LOGGER.debug(
            "BlyClimate: Entity Registry geändert: %s",
            event.data
        )

        hass.async_create_task(
            coordinator.async_refresh()
        )

    unsub_entity = hass.bus.async_listen(
        er.EVENT_ENTITY_REGISTRY_UPDATED,
        entity_registry_changed,
    )

    entry.async_on_unload(unsub_entity)

    # -------------------------------------------------
    # DEVICE-REGISTRY-ÄNDERUNGEN
    # -------------------------------------------------

    @callback
    def device_registry_changed(event: Event):

        _LOGGER.debug(
            "BlyClimate: Device Registry geändert: %s",
            event.data
        )

        hass.async_create_task(
            coordinator.async_refresh()
        )

    unsub_device = hass.bus.async_listen(
        dr.EVENT_DEVICE_REGISTRY_UPDATED,
        device_registry_changed,
    )

    entry.async_on_unload(unsub_device)

    # -------------------------------------------------
    # SENSORWERT-ÄNDERUNGEN
    # -------------------------------------------------

    @callback
    def state_changed(event: Event):

        entity_id = event.data.get("entity_id")

        if not entity_id:
            return

        # Nur Änderungen an normalen Sensoren berücksichtigen
        if not entity_id.startswith("sensor."):
            return

        # Vollständigen Scan erneut durchführen.
        # Dadurch werden auch bisher unbekannte Geräte erkannt,
        # deren Sensoren erst später verfügbar werden.

        hass.async_create_task(
            coordinator.async_refresh()
        )

    unsub_state = hass.bus.async_listen(
        EVENT_STATE_CHANGED,
        state_changed,
    )

    entry.async_on_unload(unsub_state)

    # -------------------------------------------------
    # ERSTER SCAN
    # -------------------------------------------------

    await coordinator.async_refresh()

    # -------------------------------------------------
    # SENSOR-PLATTFORM
    # -------------------------------------------------

    await hass.config_entries.async_forward_entry_setups(
        entry,
        PLATFORMS
    )

    return True


async def async_unload_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
):

    unload_ok = await hass.config_entries.async_unload_platforms(
        entry,
        PLATFORMS
    )

    if unload_ok:

        hass.data[DOMAIN].pop(entry.entry_id)

    return unload_ok
