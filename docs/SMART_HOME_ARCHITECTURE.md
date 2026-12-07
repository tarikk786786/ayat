# AYAT Smart Home Architecture

- **Primary Hub:** Home Assistant (`HA_URL` + `HA_TOKEN` in `.env`, never hardcoded)
- **Supported Protocols:** Matter/Thread, Zigbee2MQTT, Z-Wave JS, MQTT/Mosquitto, ESPHome, Wi-Fi/BLE, SmartThings/Google Home/Apple Home/Alexa bridges
- **Backend Module:** `core/smart_home.py`
  - Live entity discovery via Home Assistant `GET /api/states`
  - Service execution via `POST /api/services/<domain>/<service>`
  - Persistent SQLite registry (`smarthome_devices`, `smarthome_automations`, `smarthome_audit_logs`) in `memory/ayat_os.db`
  - Hinglish/Hindi/Urdu voice command parser (`parse_smarthome_voice_command`)
- **Frontend Window:** `dashboard/web/src/components/SmartHomeCenter.tsx` (`Smart Home` window)
