# Smart Home Setup Guide

1. Set `HA_URL` (e.g., `http://homeassistant.local:8123`) and `HA_TOKEN` (Long-Lived Access Token) in `Mark-LVIII/.env`.
2. Optionally set `MQTT_BROKER` for Mosquitto / Zigbee2MQTT diagnostics.
3. Start AYAT (`dashboard/server.py` or desktop app) and open the **Smart Home** floating window.
4. Run Discovery to import Home Assistant entities or pair devices via `/api/smarthome/device/pair`.
