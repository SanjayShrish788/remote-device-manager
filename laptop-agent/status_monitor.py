"""Collects local system metrics for the Firestore device document.

psutil.cpu_percent() compares against the last time it was called, so the
first reading per process is meaningless (often 0.0) - this is fine since
main.py calls collect_metrics() once per poll cycle for the life of the
process, giving a real reading from the second poll onward.
"""

import platform
import socket

import psutil


def collect_metrics() -> dict:
    battery = psutil.sensors_battery()
    return {
        "device_name": socket.gethostname(),
        "os_version": platform.platform(),
        "cpu_usage_percent": round(psutil.cpu_percent(interval=None)),
        "ram_usage_percent": round(psutil.virtual_memory().percent),
        "battery_percentage": round(battery.percent) if battery else None,
    }
