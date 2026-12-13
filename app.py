import json
import re
import shutil
import socket
import subprocess
from datetime import datetime
from pathlib import Path

from flask import Flask, jsonify, render_template


app = Flask(__name__)
UPTIME_FILE = Path("/proc/uptime")
TEMPERATURE_FILE = Path("/sys/class/thermal/thermal_zone0/temp")
THROTTLING_FLAGS = (
    "Undervoltage",
    "CPU frequency capping",
    "Throttling",
    "Soft temperature limit",
)


def ethernet_ipv4():
    try:
        result = subprocess.run(
            ["ip", "-j", "-4", "address", "show", "dev", "eth0", "scope", "global"],
            capture_output=True,
            text=True,
            check=True,
            timeout=2,
        )
        interfaces = json.loads(result.stdout)
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError):
        return "Unavailable"

    addresses = interfaces[0].get("addr_info", []) if interfaces else []
    return addresses[0]["local"] if addresses else "Unavailable"


def uptime():
    try:
        seconds = float(UPTIME_FILE.read_text().split()[0])
    except (OSError, ValueError, IndexError):
        return "Unavailable"

    hours, seconds_left = divmod(int(seconds), 3600)
    days, hours = divmod(hours, 24)
    minutes = seconds_left // 60
    if days:
        return f"{days}d {hours}h {minutes}m"
    if hours:
        return f"{hours}h {minutes}m"
    return f"{minutes}m"


def temperature():
    try:
        millidegrees = int(TEMPERATURE_FILE.read_text())
    except (OSError, ValueError):
        return "Unavailable"
    return f"{millidegrees / 1000:.1f} °C"


def read_throttled_flags():
    try:
        result = subprocess.run(
            ["vcgencmd", "get_throttled"],
            capture_output=True,
            check=True,
            timeout=1,
        )
    except (OSError, subprocess.SubprocessError):
        return None

    match = re.fullmatch(rb"throttled=0x([0-9a-fA-F]{1,8})", result.stdout.strip())
    return int(match[1], 16) if match else None


def describe_throttling_flags(flags):
    return ", ".join(
        label for bit, label in enumerate(THROTTLING_FLAGS) if flags & (1 << bit)
    ) or "None"


def power_status():
    flags = read_throttled_flags()
    if flags is None or flags & ~0x000F000F:
        summary = "Unavailable"
    elif flags == 0:
        summary = "Normal"
    else:
        return {
            "power_summary": "",
            "power_active": describe_throttling_flags(flags),
            "power_since_boot": describe_throttling_flags(flags >> 16),
        }

    return {"power_summary": summary, "power_active": "", "power_since_boot": ""}


def read_status():
    disk = shutil.disk_usage("/")
    gibibyte = 1024**3
    return {
        "ipv4": ethernet_ipv4(),
        "uptime": uptime(),
        "temperature": temperature(),
        "disk_free": f"{disk.free / gibibyte:.1f} GiB",
        **power_status(),
        "updated": datetime.now().strftime("%H:%M:%S"),
    }


@app.get("/")
def dashboard():
    return render_template("index.html", hostname=socket.gethostname(), status=read_status())


@app.get("/api/status")
def status_api():
    response = jsonify(read_status())
    response.headers["Cache-Control"] = "no-store"
    return response
