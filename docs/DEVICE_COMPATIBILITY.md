# Smart Home Device Compatibility & Onboarding

1. **Lighting & Power:** `light`, `switch`, `fan` (Wi-Fi, Zigbee2MQTT, Matter, Z-Wave)
2. **Climate:** `climate` (ACs, thermostats, heaters — temperature & mode control)
3. **Security & Access:** `lock`, `cover` (blinds/garage), `alarm_control_panel`, `camera` (explicit confirmation required)
4. **Sensors & Energy:** `sensor`, `binary_sensor` (motion, temp, humidity, air quality, smoke/gas/leak, energy meters)
5. **Onboarding Steps:** Discover (`POST /api/smarthome/discover`) -> Approve & Pair (`POST /api/smarthome/device/pair`) -> Assign Room & Test Control -> Audit Log.
