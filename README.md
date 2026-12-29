# GTA 6 Vice HUD — Xiaomi Smart Band 9 Pro (`336×480`)

A 1:1 recreation of the Grand Theft Auto VI HUD as a **Xiaomi Smart Band 9 Pro** (`DeviceType="367"`, `336×480`, `Radius="28"`) watchface, featuring an interactive HTML/Canvas simulator and an offline EasyFace Gen2 `.bin` build pipeline.

> **Current Status:** Phase 2 Draft — Interactive HTML preview (`preview/gta6-watchface-preview.html`) and parameterized XML `.bin` draft pipeline (`generate_watchface.py`) are verified. Final `.bin` style and full **Route 2** Lua implementation (`app/lua/main.lua`) are staged pending final HTML sign-off.

---

## Repository Layout

| Path | Purpose |
|---|---|
| [`preview/gta6-watchface-preview.html`](preview/gta6-watchface-preview.html) | Self-contained 1:1 `336×480` watchface simulator with Route 2 HR/Stress auto state machine, 9 scenario presets, and `#tapWantedArea` manual override |
| [`theme.json`](theme.json) | Parameterized palette, layout coordinates, Route 2 HR thresholds, and Band 9 Pro `SRC ID` bindings |
| [`generate_watchface.py`](generate_watchface.py) | Generates 4× supersampled sprites, `.fprj` XML + `AOD/AOD.fprj`, `draft_composite_check.png`, and compiles `GTA6_Draft.bin` |
| [`build_watchface.py`](build_watchface.py) | Offline EasyFace Gen2 (`Compiler.exe`) CLI wrapper (`TEMP` isolation + pipe-safe `adb.exe` cleanup) |
| [`SPEC.md`](SPEC.md) | Band 9 Pro (`DeviceType="367"`) widget & `SourceDataList` hardware reference |
| [`docs/ROUTE2_SPEC.md`](docs/ROUTE2_SPEC.md) | Route 2 HR+Stress hysteresis state machine, manual tap override, and EasyFace XML vs. Lua feasibility |
| [`docs/SIMULATOR.md`](docs/SIMULATOR.md) | Local simulator & emulator findings (`MiWatchEmulator`, EasyFace, WSL2 LVGL, Xiaomi Vela AIoT-IDE) |
| [`docs/PUBLISHING_BAND_BBS.md`](docs/PUBLISHING_BAND_BBS.md) | Publishing checklist for **米坛社区 BandBBS**, **AstroBox**, and GitHub Releases |

---

## 1. Interactive HTML Preview

Open [`preview/gta6-watchface-preview.html`](preview/gta6-watchface-preview.html) directly in Microsoft Edge or Chrome (no build step required):

- **Pure `#000000` OLED / Vice City Night** backdrop toggle + **1× / 1.5×** zoom + **20px safe-zone grid**
- **Vitals Bars (Top-Left):** Pink Health (only bar with 50% vertical divider; pulses `#EF4444` at `≤20%`), Mint Stamina, Purple Focus (zero midpoint dividers)
- **Route 2 Auto Mode:** Interactive **Heart Rate (`55–185 BPM`)** & **Stress (`0–100`)** sliders with hysteresis and rapid peak cool-down (`≥150 → <110`)
- **Manual Override:** Tap the top-right wanted stars on the watchface (`#tapWantedArea`) to cycle all GTA 6 wanted states with a 15-second auto-return countdown in the debug panel

Optional URL query parameters for direct state inspection:
- `?preset=idle|blue_circles|red_circles_sight|red_circles_lost|red_zone_in|red_zone_hollow|red_zone_out|low_alert|aod`
- `?sightPhase=red|blue` (locks `red_circles` flash phase when `inSight === true`)
- `?hr=136&stress=78`

---

## 2. Building the Draft `.bin` Locally

### Prerequisites
1. Python 3.10+ with **Pillow** (`PIL`) installed
2. Offline EasyFace Gen2 Compiler (`m0tral/Easyface` v4.51) placed under `toolchain/EasyFace_Gen2_CompilerV451/` (excluded from Git via `.gitignore`)

### Build Command (Windows PowerShell)
```powershell
python .\generate_watchface.py
```

Outputs (all under `build/`, excluded from Git):
- `build/output/GTA6_Draft.bin` — compiled watchface binary (`666,396` / `1,875,887` bytes ceiling, ~35.5%)
- `build/output/GTA6_Draft.info` — device & ID metadata (`MiBand9Pro`, `DeviceVersion="7.1.0"`)
- `build/output/draft_composite_check.png` — composite visual check of generated sprites
- `build/src/AOD/AOD.fprj` — minimal `#000000` AOD screen (`~1.49%` measured OPR)

---

## License

Released under the [MIT License](LICENSE).

