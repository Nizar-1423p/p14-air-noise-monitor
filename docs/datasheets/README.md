# P14 Official Sensor Datasheets & Critical Hardware Limits

This folder stores the official manufacturer datasheets used to derive all wiring constraints, ADC/I2S parameters, and calibration equations in `specs/00_SYSTEM_CONTRACT.md`.

| File | Sensor | Power & Interface | Critical Physical & Software Constraints |
| :--- | :--- | :--- | :--- |
| `inmp441.pdf` | **InvenSense / TDK INMP441** (MEMS I2S Mic) | `1.8–3.3 V` (**Abs Max `3.63 V` — NEVER `5 V`!**), 24-bit `I2S` | Sensitivity `-26 dBFS` @ `94 dB SPL` (`120 dB SPL @ 0 dBFS`, EIN `33 dBA`). Effective passband at `16 kHz`: `60 Hz – 6.77 kHz` (`0.423 × fs`). Keep `I2S` wires short (`<= 10–15 cm`, `f_SCK = 1.024 MHz`). Tie `L/R` to `GND` (Left), `0.1 µF` bypass cap on `VDD`, `100 kΩ` / internal pulldown on `SD`. Outputs zeros for first `2^18` clocks (`~256 ms` @ `16 kHz`). Never drive `SCK/WS` without `VDD`, keep bottom port unobstructed, never blow air or apply liquid near port. |
| `MQ-135.pdf` | **Hanwei MQ-135** ($\text{SnO}_2$ Air Quality Gas Sensor) | `Vc = VH = 5.0 V ± 0.1 V` (`RH = 33 Ω ± 5%`, `PH < 800 mW`), Analog `AOUT` | Recommended load resistor `RL ≈ 20 kΩ` (`10–47 kΩ`; check SMD code `103`/`203` vs cheap `102` = `1 kΩ`). Sensing resistance `Rs = 30–200 kΩ` (@ `100 ppm NH3`). Requires `> 24 h` initial preheat (burn-in) and `20–30 min` stabilization before baseline calibration. Sensitive to `NH3`, `Alcohol`, `Benzene`, `Smoke`, `VOCs` (cross-sensitive; NOT an NDIR $\text{CO}_2$ sensor). Strong Temp/RH dependence (`Fig. 4`) compensated via `DHT22`. |
| `AM2302_Aosong.pdf` | **Aosong AM2302 / DHT22** (Temp & Humidity) | `3.3–5.5 V` (`3.3 V` used for ESP32 GPIO safety), Single-Bus (`SDA`) | At `3.3 V`, cable length MUST be `<= 100 cm` (`10–30 cm` ideal). Requires `4.7–5.1 kΩ` pull-up (`Rp < 25 kΩ`) on bare 4-pin units. Wait `>= 2 s` after power-up before first read; minimum sampling period `2 s`. Mount physically **below** and thermally separated from `MQ-135` heat source. Avoid direct sunlight/UV. **High ethanol vapor (Kolonya) permanently damages the capacitive humidity layer** — isolate during `MQ-135` tests. Soldering `< 300 °C` for `< 3 s`. |

## General Wiring Rule
- Power all sensors in **parallel** with a single **common `GND`** (`5 V` for `MQ-135`, `3.3 V` for `INMP441` and `DHT22`). **No relay** is required.
