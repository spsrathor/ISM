# Internet Speed Meter

A small Windows desktop utility that shows live upload and download speed in a compact overlay near the taskbar. It also includes a tray menu, a dashboard for active network connections, and an optional "run on startup" toggle.

## Features

- Live upload and download speed overlay
- System tray menu
- Active connections dashboard
- Windows startup registration
- Lightweight polling with `psutil`

## Requirements

- Windows 10 or Windows 11
- Python 3.11+
- Dependencies from `requirements.txt`

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Run

```powershell
.\.venv\Scripts\python.exe ism\src\main.py
```

You can also run `start_ism.vbs` after creating the virtual environment. The script resolves paths relative to the repository folder, so it does not depend on a hardcoded local drive path.

## Notes

- The app uses Windows APIs to position the overlay near the taskbar.
- Some process/network details may be limited by Windows permissions.
- Local files such as `.venv`, logs, and Python bytecode are ignored by Git.
