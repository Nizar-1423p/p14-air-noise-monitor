# P14 — Okan Air Monitor (V1)

Real-time indoor/outdoor campus **Air Quality & Noise Monitoring System** built for Istanbul Okan University using 4 physical metrics: **Air Quality Score (`eCO2 Est.`)**, **Noise Level (`dBA`)**, **Temperature (`°C`)**, and **Humidity (`%`)**.

## System Architecture & Data Flow
`[ESP32: INMP441 + MQ-135 + DHT22]` --(Plain HTTP POST / 5s, 6 raw fields)--> `[Laptop Backend: Python FastAPI + SQLite WAL]` <--(REST API / 5s poll)-- `[Flutter Android App: Dashboard, Alerts, Reports/CSV, Settings]`

- **ESP32 (`firmware/`):** Reads raw physical values and runs the pre-verified `16 kHz` IEC 61672-1 A-weighting filter (`a_weighting.h`, max error `0.0805 dB`). No TLS overhead and no gas chemistry math on-device.
- **Backend (`backend/`):** Owns all gas/audio math (`Rs`, `GeorgK`, `Air Score`, `eCO2 Est.`, logarithmic `Leq` averaging), `Indoor/Outdoor` alert rules, SQLite storage, CSV export, and optional Telegram notifications.
- **Mobile App (`mobile_app/`):** Flutter `3.50.x` Android APK (plus Chrome preview for layout development) with live dashboard, trend charts, active alerts, CSV report sharing, and `Local / Cloud` server switching.

## Repository Structure
```text
p14-air-noise-monitor/
├── specs/
│   └── 00_SYSTEM_CONTRACT.md   # Shared cross-role contract (v1.5 FINAL)
├── docs/
│   └── datasheets/             # Official sensor datasheets & hardware limits
├── firmware/
│   ├── platformio.ini          # Locked PlatformIO envs (esp32dev, test_sensors, test_net)
│   └── include/
│       ├── a_weighting.h       # Pre-verified 16 kHz dBA filter (READ-ONLY)
│       └── sensors.h           # Locked Role 1 <-> Role 2 interface
├── backend/
│   ├── requirements.txt        # Python 3.10+ compatible dependencies
│   └── thresholds.json         # Calibration defaults, limits & recommendations
├── mobile_app/                 # Flutter 3.50.x scaffold (android, web + pubspec.lock)
└── tools/
    └── simulator.py            # Zero-dependency ESP32 HTTP telemetry simulator
```

## Quick Start Commands

> Note: Flutter scaffold and tools/simulator.py run immediately; Backend and ESP32 commands become active once Roles 1–3 merge their branches.

### 1. Backend (Python 3.10+)
```bash
# macOS / Linux
python3 -m venv backend/.venv
backend/.venv/bin/pip install --only-binary=:all: -r backend/requirements.txt
backend/.venv/bin/uvicorn backend.main:app --host 0.0.0.0 --port 8000

# Windows PowerShell
python -m venv backend\.venv
backend\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r backend\requirements.txt
backend\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```
Open API docs at `http://127.0.0.1:8000/docs` and health check at `http://127.0.0.1:8000/api/v1/health`.

### 2. Telemetry Simulator (No ESP32 Required)
```bash
python3 tools/simulator.py --mode normal --url http://127.0.0.1:8000
python3 tools/simulator.py --mode e2e --url http://127.0.0.1:8000
```
*(Use `python` instead of `python3` on Windows).*

### 3. ESP32 Firmware (PlatformIO)
```bash
cd firmware
pio run -e test_sensors   # Role 1 standalone sensor & DSP tests
pio run -e test_net       # Role 2 standalone Wi-Fi/HTTP tests
pio run -e esp32dev       # Full integrated firmware build
```

### 4. Flutter Mobile App (`Flutter >= 3.50.0`)
```bash
cd mobile_app
flutter pub get
flutter analyze
flutter test
flutter build apk --debug
```

## Git Workflow & Branch Rules
- **NEVER push directly to `main`.**
- Work exclusively on your assigned role branch:
  - Role 1 (`FW-Sensors`): `role-1-sensors`
  - Role 2 (`FW-Net`): `role-2-network`
  - Role 3 (`Backend & DB`): `role-3-backend`
  - Role 4 (`App Core`): `role-4-app-core`
  - Role 5 (`Alerts, Reports & QA`): `role-5-alerts-qa`
- Edit ONLY the files listed under your role in `specs/00_SYSTEM_CONTRACT.md` (Section 5).
- Open a **Pull Request -> `main`** with real pasted test/build output (`pytest -v`, `pio run`, or `flutter analyze && flutter test`).
