import json
import shutil
import socket
import subprocess
from datetime import datetime
from pathlib import Path

from flask import Flask, jsonify, render_template


app = Flask(__name__)
UPTIME_FILE = Path("/proc/uptime")
TEMPERATURE_FILE = Path("/sys/class/thermal/thermal_zone0/temp")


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


def read_status():
    disk = shutil.disk_usage("/")
    gibibyte = 1024**3
    return {
        "ipv4": ethernet_ipv4(),
        "uptime": uptime(),
        "temperature": temperature(),
        "disk_free": f"{disk.free / gibibyte:.1f} GiB",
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
