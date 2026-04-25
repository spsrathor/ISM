# Internet Speed Meter

Internet Speed Meter is a small Windows desktop utility that shows live upload and download speed near the taskbar and provides a PySide6 dashboard for investigating active network connections.

![App icon](icon.png)

## Features

- Compact taskbar speed meter for live download/upload activity
- System tray icon and menu
- Dashboard with live traffic chart, metric cards, estimated bandwidth breakdown, structured filters, and connection details
- Optional "run on startup" toggle using the current user's Windows Run registry key
- Local-only monitoring with `psutil`; no telemetry or external lookup service

## Requirements

- Windows 10 or Windows 11
- Python 3.11 or newer
- Dependencies from `requirements.txt`

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Run

```powershell
.\.venv\Scripts\python.exe ism\src\main.py
```

You can also run `start_ism.vbs` after creating the virtual environment. The script resolves paths relative to the repository folder, so it does not depend on a hardcoded local drive path.

## Tests

Install the development extra, then run the tests:

```powershell
.\.venv\Scripts\python.exe -m pip install -e .[dev]
.\.venv\Scripts\python.exe -m pytest
```

For a quick syntax check without installing dev tools:

```powershell
python -m compileall ism\src
```

## Notes and Limitations

- The taskbar embed uses Windows APIs and may fall back to a topmost overlay if Explorer rejects parenting.
- Some process names and connection details may require administrator permissions on Windows.
- Per-app, per-host, and per-connection bandwidth values are live estimates derived from active connections and total adapter throughput. Total download/upload speed uses adapter counters.
- Runtime logs are written to `%LOCALAPPDATA%\InternetSpeedMeter\internet_speed_meter.log`.

## Repository Hygiene

The repository intentionally excludes local virtual environments, logs, bytecode caches, and generated build/test artifacts. Do not commit `.venv`, `__pycache__`, `.pytest_cache`, or runtime logs.

## License

MIT License. See [LICENSE](LICENSE).
