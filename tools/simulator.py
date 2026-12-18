#!/usr/bin/env python3
"""
Standalone HTTP telemetry simulator for P14 Smart Air & Noise Monitoring (V1).
Zero external dependencies (Python stdlib only) so Roles 3, 4, and 5 can run it immediately.

Examples:
  python3 tools/simulator.py --mode normal
  python3 tools/simulator.py --mode danger --count 4
  python3 tools/simulator.py --mode warmup --count 3
  python3 tools/simulator.py --mode null_dht --count 2
  python3 tools/simulator.py --mode e2e --url http://127.0.0.1:8000
"""

import argparse
import json
import math
import sys
import time
import urllib.error
import urllib.request


def http_json(method, url, payload=None, api_key=None, timeout=4.0):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    if api_key:
        headers["X-API-Key"] = api_key
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8")
            return resp.status, json.loads(body) if body else {}
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        return exc.code, body
    except urllib.error.URLError as exc:
        return -1, str(exc.reason)


def build_packet(mode, step):
    if mode == "normal":
        return {
            "temp_c": round(23.2 + 0.4 * math.sin(step * 0.3), 1),
            "humidity_pct": round(48.0 + 1.5 * math.cos(step * 0.2), 1),
            "gas_mv": int(620 + 25 * math.sin(step * 0.5)),
            "noise_raw_db": round(42.0 + 2.5 * math.sin(step * 0.7), 1),
            "warmed_up": True,
            "audio_ok": True,
        }
    if mode == "danger":
        # Exceeds both indoor (>55 dBA) and outdoor (>70 dBA) danger limits
        return {
            "temp_c": 24.0,
            "humidity_pct": 50.0,
            "gas_mv": 2200,
            "noise_raw_db": 75.5,
            "warmed_up": True,
            "audio_ok": True,
        }
    if mode == "null_dht":
        return {
            "temp_c": None,
            "humidity_pct": None,
            "gas_mv": 650,
            "noise_raw_db": 44.0,
            "warmed_up": True,
            "audio_ok": True,
        }
    if mode == "warmup":
        return {
            "temp_c": 22.8,
            "humidity_pct": 47.5,
            "gas_mv": 2850,  # High cold-heater voltage; Backend must exclude from alerts
            "noise_raw_db": 43.2,
            "warmed_up": False,
            "audio_ok": True,
        }
    raise ValueError(f"Unsupported mode: {mode}")


def run_e2e_golden_packet(base_url, api_key):
    print("=== Running Contract v1.5 End-to-End Golden Packet ===")

    # Save existing settings so p14.db calibration is restored after the E2E check
    orig_settings = None
    code, current_bundle = http_json("GET", f"{base_url}/api/v1/settings")
    if code == 200 and isinstance(current_bundle, dict) and isinstance(current_bundle.get("settings"), dict):
        orig_settings = current_bundle["settings"]
    else:
        print(f"[WARN] Could not back up current settings (HTTP {code}); continuing...")

    try:
        settings_patch = {
            "vc_volts": 5.0,
            "rl_kohm": 10.0,
            "r_clean_kohm": 42.5,
            "c_cal_db": 0.0,
            "temp_offset_c": 0.0,
            "hum_offset_pct": 0.0,
            "mode": "indoor",
        }
        code, body = http_json("PATCH", f"{base_url}/api/v1/settings", settings_patch, api_key)
        if code != 200:
            print(f"[FAIL] PATCH /settings returned HTTP {code}: {body}")
            return 1

        packet = {
            "temp_c": 20.0,
            "humidity_pct": 55.0,
            "gas_mv": 1250,
            "noise_raw_db": 60.0,
            "warmed_up": True,
            "audio_ok": True,
        }
        code, body = http_json("POST", f"{base_url}/api/v1/readings", packet, api_key)
        if code != 201:
            print(f"[FAIL] POST /readings returned HTTP {code}: {body}")
            return 1

        code, latest = http_json("GET", f"{base_url}/api/v1/readings/latest")
        if code != 200 or not isinstance(latest, dict):
            print(f"[FAIL] GET /latest returned HTTP {code}: {latest}")
            return 1

        r = latest.get("reading") or {}
        checks = [
            ("temp_status == 'good'", r.get("temp_status") == "good", r.get("temp_status")),
            ("humidity_status == 'good'", r.get("humidity_status") == "good", r.get("humidity_status")),
            ("air_score == 60", r.get("air_score") == 60, r.get("air_score")),
            (
                "eco2_est_ppm in [961.0, 963.0]",
                r.get("eco2_est_ppm") is not None and 961.0 <= r["eco2_est_ppm"] <= 963.0,
                r.get("eco2_est_ppm"),
            ),
            ("air_status == 'moderate'", r.get("air_status") == "moderate", r.get("air_status")),
            ("noise_db == 60.0", r.get("noise_db") == 60.0, r.get("noise_db")),
            ("noise_status == 'danger'", r.get("noise_status") == "danger", r.get("noise_status")),
            ("overall_status == 'danger'", latest.get("overall_status") == "danger", latest.get("overall_status")),
        ]

        all_ok = True
        for label, passed, actual in checks:
            tag = "PASS" if passed else "FAIL"
            if not passed:
                all_ok = False
            print(f"[{tag}] {label:32s} | got: {actual}")

        print(f"\nE2E GOLDEN PACKET: {'ALL PASSED' if all_ok else 'FAILED'}")
        return 0 if all_ok else 1
    finally:
        if orig_settings is not None:
            r_code, r_body = http_json("PATCH", f"{base_url}/api/v1/settings", orig_settings, api_key)
            if r_code == 200:
                print("[INFO] Restored original device_settings successfully.")
            else:
                print(f"[WARN] Failed to restore original settings (HTTP {r_code}): {r_body}")


def main():
    parser = argparse.ArgumentParser(description="P14 ESP32 HTTP Telemetry Simulator")
    parser.add_argument("--url", default="http://127.0.0.1:8000", help="Backend base URL")
    parser.add_argument("--mode", choices=["normal", "danger", "null_dht", "warmup", "e2e"], default="normal")
    parser.add_argument("--interval", type=float, default=5.0, help="Seconds between POSTs")
    parser.add_argument("--count", type=int, default=0, help="Number of packets (0 = infinite)")
    parser.add_argument("--api-key", default=None, help="Optional X-API-Key header for V2")
    args = parser.parse_args()

    base_url = args.url.rstrip("/")
    if args.mode == "e2e":
        sys.exit(run_e2e_golden_packet(base_url, args.api_key))

    print(f"Simulating mode='{args.mode}' -> {base_url}/api/v1/readings every {args.interval}s (Ctrl+C to stop)")
    step = 0
    try:
        while args.count == 0 or step < args.count:
            pkt = build_packet(args.mode, step)
            code, body = http_json("POST", f"{base_url}/api/v1/readings", pkt, args.api_key)
            print(f"[{step + 1:03d}] HTTP {code} | sent={pkt} | resp={body}")
            step += 1
            if args.count == 0 or step < args.count:
                time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\nSimulator stopped.")


if __name__ == "__main__":
    main()
