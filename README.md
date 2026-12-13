# NekoPi status dashboard

A read-only page for the Pi's Ethernet IPv4 address, uptime, CPU temperature, free disk space, power and throttling flags, and service status. It refreshes every ten seconds and shows the time of the last successful reading.

## First run

From Windows PowerShell, copy the ZIP from the folder where you downloaded it.

```powershell
scp .\NekoPi-Dashboard.zip nekoyusef@192.168.1.47:
ssh nekoyusef@192.168.1.47
```

In your SSH session on the Pi, unpack the source and install Flask and Waitress from Debian’s package repositories.

```bash
python3 -m zipfile -e ~/NekoPi-Dashboard.zip ~/nekopi-dashboard
cd ~/nekopi-dashboard
sudo apt install python3-flask python3-waitress
waitress-serve --listen=192.168.1.47:8080 app:app
```

Open [the dashboard](http://192.168.1.47:8080/) from Windows while Waitress is running. `Ctrl+C` in the SSH terminal stops the dashboard server.

## Configure monitored services

The Services card monitors `nekopi-dashboard.service` by default. It shows the systemd state of each configured service and the age of its main process when running.

To monitor additional services, add an `Environment` line to the `[Service]` section of the dashboard's override using `sudo systemctl edit nekopi-dashboard.service`. Set `NEKOPI_SERVICES` to the full comma-separated list of system unit names you want to monitor.

```ini
[Service]
Environment="NEKOPI_SERVICES=nekopi-dashboard.service,my-server.service"
```

Save the override and restart the dashboard using `sudo systemctl restart nekopi-dashboard.service`.

## How it works

- `app.py` reads `eth0` through the `ip` command, uptime from `/proc/uptime`, and temperature from `/sys/class/thermal/thermal_zone0/temp`. Python reports free space on `/`.
- `templates/index.html` renders the page and polls `/api/status` for new readings.
- Waitress listens on the Pi’s reserved Ethernet address on port 8080. Flask handles the HTTP requests and serves the page.

To compare the displayed metrics with the Pi’s own commands, try `ip -br -4 addr show eth0`, `uptime`, `vcgencmd measure_temp`, and `df -h /` in a second SSH session.
