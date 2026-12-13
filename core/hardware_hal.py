"""core/hardware_hal.py — Honest Portable Hardware Abstraction Layer (HAL).

Reports real host device readiness (mics, speakers, display, battery, network) while
marking unattached portable hardware interfaces (physical buttons, LEDs, touch/GPIO sensors)
as FUTURE_PORTABLE_ADAPTER / NOT_CONNECTED without fabricating device presence.
"""
from __future__ import annotations

import importlib.util
import platform
from typing import Any


def probe_hardware_hal() -> dict[str, Any]:
    sys_name = platform.system()
    interfaces: dict[str, dict[str, Any]] = {}

    # Microphone & Speaker via sounddevice when installed
    if importlib.util.find_spec("sounddevice") is not None:
        try:
            import sounddevice as sd
            devs = sd.query_devices()
            mics = [d.get("name") for d in devs if int(d.get("max_input_channels") or 0) > 0]
            spks = [d.get("name") for d in devs if int(d.get("max_output_channels") or 0) > 0]
            interfaces["microphone"] = {"status": "DETECTED" if mics else "NO_INPUT_DEVICE", "count": len(mics)}
            interfaces["speaker"] = {"status": "DETECTED" if spks else "NO_OUTPUT_DEVICE", "count": len(spks)}
        except Exception as exc:
            interfaces["microphone"] = {"status": "PROBE_ERROR", "error": type(exc).__name__}
            interfaces["speaker"] = {"status": "PROBE_ERROR", "error": type(exc).__name__}
    else:
        interfaces["microphone"] = {"status": "DRIVER_MISSING", "count": 0}
        interfaces["speaker"] = {"status": "DRIVER_MISSING", "count": 0}

    # Camera driver availability (cv2 optional)
    has_cv2 = importlib.util.find_spec("cv2") is not None
    interfaces["camera"] = {"status": "DRIVER_AVAILABLE" if has_cv2 else "NOT_INSTALLED"}

    # Display
    interfaces["display"] = {"status": "HOST_OS_MANAGED", "platform": sys_name}

    # Power / Battery & Network via psutil
    try:
        import psutil
        batt = psutil.sensors_battery()
        interfaces["power_state"] = (
            {"status": "BATTERY_PRESENT", "percent": batt.percent, "plugged": bool(batt.power_plugged)}
            if batt is not None
            else {"status": "AC_OR_NO_BATTERY_SENSOR"}
        )
        addrs = psutil.net_if_stats()
        up_ifaces = [k for k, v in addrs.items() if v.isup]
        interfaces["network_state"] = {"status": "UP" if up_ifaces else "DOWN", "active_interfaces": len(up_ifaces)}
    except Exception as exc:
        interfaces["power_state"] = {"status": "UNKNOWN", "error": type(exc).__name__}
        interfaces["network_state"] = {"status": "UNKNOWN", "error": type(exc).__name__}

    # Future portable / embedded hardware interfaces (honest unattached status)
    for slot, note in (
        ("touch_input", "Host OS pointer/touch abstraction; portable SBC capacitive touch adapter pending."),
        ("physical_buttons", "GPIO / HID push-to-talk hardware interface (unattached on desktop)."),
        ("led_indicators", "Hardware PWM/NeoPixel aura ring adapter (software VXE active instead)."),
        ("sensor_extensions", "I2C/UART environmental/presence sensor adapter slot (not connected)."),
    ):
        interfaces[slot] = {"status": "FUTURE_PORTABLE_ADAPTER", "connected": False, "note": note}

    ready_count = sum(1 for v in interfaces.values() if v.get("status") in ("DETECTED", "DRIVER_AVAILABLE", "HOST_OS_MANAGED", "UP", "BATTERY_PRESENT", "AC_OR_NO_BATTERY_SENSOR"))
    return {
        "ok": True,
        "platform": sys_name,
        "interfaces": interfaces,
        "summary": {"detected_or_host_managed": ready_count, "total_slots": len(interfaces)},
    }
