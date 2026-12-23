# [B]lyClimate

A Home Assistant custom integration for calculating
absolute humidity and dew point.

## Features

- Automatic discovery of temperature sensors
- Automatic discovery of humidity sensors
- Absolute humidity calculation (g/m³)
- Dew point calculation (°C)
- Automatic device and sensor management

## Installation

1. Copy the `blyclimate` folder into
   `custom_components`.
2. Restart Home Assistant.
3. Navigate to Settings → Devices & Services.
4. Add the BlyClimate integration.

## Requirements

Each source device must provide exactly one
temperature sensor and one humidity sensor.