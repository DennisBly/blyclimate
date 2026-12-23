[B]lyClimate

A Home Assistant custom integration for calculating absolute humidity and dew point.

BlyClimate automatically discovers temperature and humidity sensors belonging to the same Home Assistant device and creates two additional calculated sensors.

## Features
Automatic discovery of temperature sensors
Automatic discovery of humidity sensors
Absolute humidity calculation (g/m³)
Dew point calculation (°C)
Automatic device and sensor management
German and English translations

## Installation via HACS
Open HACS in Home Assistant.
Open the custom repositories section.
Add https://github.com/DennisBly/blyclimate.
Select Integration as the category.
Install BlyClimate.
Restart Home Assistant.
Navigate to Settings → Devices & Services.
Add the BlyClimate integration.

## Requirements
Each source device must provide exactly:

One temperature sensor.
One humidity sensor.

Both sensors must belong to the same Home Assistant device.

## Calculated sensors
Sensor	Unit
Absolute humidity	g/m³
Dew point	°C
Support and feedback

## Found a bug or have a suggestion?

Please open an issue: https://github.com/DennisBly/blyclimate/issues

## Development status

BlyClimate is currently in beta testing. Feedback and suggestions are welcome.
