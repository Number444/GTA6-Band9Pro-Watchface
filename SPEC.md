# GTA 6 Watchface Engineering Spec — Xiaomi Smart Band 9 Pro (`336×480`)

**Project Root:** `D:\Agent Space\GTA6-Band9Pro-Watchface`  
**HTML Source Reference:** `C:\Users\Administrator\.gemini\antigravity\brain\d60058b2-8385-4ea2-bad8-f603579af5ce\gta6-watchface-preview.html`  
**Status:** `v1.2.0` Released (EasyFace v4.51 pure-XML `.bin` verified on physical Mi Band 9 Pro; Route 2 Lua remains deferred because `Compiler.exe` lacks `luac`).

---

## 1. Verified Offline Toolchain & Build Command

- **Compiler Package:** `m0tral/EasyFace` `v4.51` (`EasyFace_Gen2_CompilerV451.zip`)  
  - SHA256: `70D4EE7A6F3595AC6C9A436B55798E5AA229C50542C89D49689A87A74A534D1E`
  - Installed at: `toolchain\EasyFace_Gen2_CompilerV451\` (`Compiler.exe`, `DeviceInfo.db`, `EasyFace_en.exe`, `adb.exe`)
- **Reference Schema & Sources:** Extracted from `ooflet/Mi-Create` (`mi_create_project.py`, `propertiesFprj.json`, `mi_create_sources.json`) and `DeviceInfo.db` (`toolchain\band9pro_deviceinfo.xml`).
- **CLI Invocation:**
  ```text
  Compiler.exe -b <full_path_to.fprj> <output_dir> <output_name.bin> 1461256429
  ```
- **Modular Wrapper (`build_watchface.py`):**
  ```powershell
  & 'D:\LLM\Mantissa\python\python.exe' 'D:\Agent Space\GTA6-Band9Pro-Watchface\build_watchface.py' 'D:\Agent Space\GTA6-Band9Pro-Watchface\smoke\GTA6_Smoke.fprj'
  ```
  - Sets `TEMP` / `TMP` to `toolchain\_tmp` (prevents `Magick.NET.net40.7.1.0.0` `UnauthorizedAccessException` on system `%TEMP%`).
  - Redirects compiler output to `<stem>_compile.log` and terminates any spawned `adb.exe` daemon so headless builds never hang on inherited pipe handles.

---

## 2. Xiaomi Smart Band 9 Pro Device Profile (`DeviceType="367"`)

Verified directly from `DeviceInfo.db` (`toolchain\band9pro_deviceinfo.xml`) and `devices.json` / `preview_sizes.json`:

| Parameter | Verified Value |
|---|---|
| **Device Name / Type ID** | `Mi Band 9 Pro` · `DeviceType="367"` (Compiler `.info`: `DeciceTypeName="MiBand9Pro"`, `DeviceVersion="7.1.0"`) |
| **Resolution / ScreenShape** | `336 × 480 px` · `RoundedRectangle` (`Radius="28"` in `DeviceInfo.db`, `48` bezel curvature in `devices.json`, `PixelFormat="0"`) |
| **Preview Image Size** | `230 × 328 px` (`Screen/@Bitmap="preview.png"`) |
| **Supported Face Types** | `(1/0/1.0.0)\|(2/101/1.0.0)\|(3/100/1.0.0)` |
| **AOD Project Path** | Subfolder `AOD\AOD.fprj` + `AOD\images\`; keep On-Pixel Ratio (OPR) `<= 10%` on pure `#000000` |
| **Compiler Size Ceiling** | `FaceInfo Size="1875887"` (~1.79 MiB limit reported by compiler `.info`); target `< 500 KB` for snappy sync & low RAM |

---

## 3. Verified `.fprj` Widget Shapes, Animations & Data Sources (`Type="367"`)

### Supported Widget Shapes (`<Widget Shape="...">`)
| Shape ID | Widget Class | Key XML Attributes |
|---:|---|---|
| `27` | `AnalogClock` (`FaceWidgetAnalogClock`) | `Background_ImageName`, `HourHand_ImageName`, `MinuteHand_Image`, `SecondHand_Image`, rotate anchors |
| `30` | `Image` (`FaceWidgetImage`) | `Bitmap`, `X`, `Y`, `Width`, `Height`, `Alpha`, `Visible_Src` |
| `31` | `ImageList` (`FaceWidgetImageList`) | `BitmapList="(0):a.png\|(1):b.png"`, `Index_Src` (or `Value_Src`), `DefaultIndex`, `Visible_Src` |
| `32` | `DigitalNumImage` (`FaceWidgetDigitalNum`) | `BitmapList="0.png\|1.png\|...\|9.png"`, `Digits`, `Alignment` (`0`=L,`1`=C,`2`=R), `Value_Src`, `Spacing`, `Blanking` |
| `34` | `Container` (`FaceWidgetContainer`) | `X`, `Y`, `Width`, `Height`, `Alpha`, `Visible_Src` |
| `35–38` | `SelectList` / `SelectItem` / `Selector` / `CustomBackgroundImage` | Theme / style switching |
| `39–41` | `Concatenate` / `RotationTextureMapper` / `ImageCacheList` | Composite sprites & rotation |
| `42` | `CircleProgressPlus` (`FaceWidgetCircleProgressPlus`) | `Rotate_xc`, `Rotate_yc`, `Radius`, `Line_Width`, `Butt_cap_ending_style_En`, `StartAngle`, `EndAngle`, `Range_Min`, `Range_Max`, `Range_Val_Src`, `Background_ImageName`, `Foreground_ImageName` |
| `43` | `CircularGauge` (`FaceWidgetCircularGauge`) | Circular needle/gauge |
| `44` | `Box` (also `LineProgress` in `Compiler.exe`) | Rectangular box / linear progress |
| `1000` / `1001` | `WeatherIcon` / `WeekIcon` | Mapped weather condition / weekday icons |

### Supported Animations & Events (`DeviceInfo.db`)
- **Animations:** `TranslateAnimation` (`Type="0"`), `FadeAnimation` (`Type="1"`), `FrameAnimation` (`Type="4"`).
- **Events:** `OtherEventTriggerEvent` (`Type="0"`), `ScreenShowEvent` (`Type="1"` — triggers on raise-to-wake!), `SourceTriggerEvent` (`Type="3"` — triggers on data-source change!).

### Verified `SourceDataList` IDs (`band9pro_deviceinfo.xml`)
| Category | `SRC ID` | Description |
|---|---:|---|
| **Time** | `0811` / `1011` / `1811` | Hour (0–23), Minute (0–59), Second (0–59) (+ Low/High single-digit IDs `0911`/`1000911`, `1111`/`1211`, `1911`/`1001911`) |
| **Date** | `1812` / `1012` / `2012` | Day, Month, Weekday (`0`=Sun..`6`=Sat) |
| **Battery** | `0841` / `1041` | Battery percent (`0–100`), Battery StatusCharge |
| **System State** | `1841` / `2041` / `3041` | Sleep/DND status (`0`/`1`), BT connection status (`0`/`1`), Screen lock status (`0`/`1`) |
| **Steps** | `0821` / `1021` / `1821` | Step count, Step goal %, Distance (km) |
| **Heart Rate** | `0822` / `1022` | Live HR BPM, HR Zone (`1`–`5`: warm-up..limit) |
| **Calories / Stress** | `0823` / `1023` / `0826` | Active Calorie, Active Calorie %, Psychological stress (`0–100`) |
| **Weather** | `3031` / `2031` | Weather icon code, Weather temp (°C) |
| **Validity Flags** | `1`–`6` | Temp (`1`/`4`), Battery (`2`/`5`), Health (`3`/`6`) valid/invalid triggers |

---

## 4. 1:1 Mapping: `gta6-watchface-preview.html` → Band 9 Pro `.fprj`

| HTML HUD Region | Band 9 Pro `.fprj` Implementation Strategy | Data Binding (`SRC ID`) |
|---|---|---|
| **Canvas & Backdrop** (`336×480`) | `Shape="30"` `Image` (`bg.png`, true `#000000` OLED) | `Visible_Src="0"` |
| **Top-Left Vitals** (3 stepped sharp bars + `16px` dark circular badges + `50%` white divider on Health) | `3×` `Shape="31"` `ImageList` (21 pre-rendered crisp `0%..100%` PNG frames at `5%` step so the `1.5px` white 50% divider, `1.5px` `#111319` outline, and low-HP/low-stamina visual states stay pixel-exact; `ScreenShowEvent` + `TranslateAnimation`/`FadeAnimation` on wake) | Health: `0841` (Battery %)<br>Stamina: `1021` (Steps %)<br>Focus: `1023` (KCAL %) |
| **Top-Right Wanted 6-Star Row** | `Shape="31"` `ImageList` (6-state composite sprite strip mapping `0..5` HR Zone / Stress to `0★..6★`, solid white vs red/hollow variants) | `1022` (HR Zone `1..5`) or `0826` (Stress `0..100`) |
| **Top-Right 3 `#7D181E` Red Heat Badges** (aligned under stars 4–6) | `3×` `Shape="31"` `ImageList` (`2` frames each: dim off vs `#7D181E` white-icon active) | Hanger: `1841` (Sleep/DND)<br>Witness: `2041` (BT Connected)<br>Car: `1041` (Charging / Activity) |
| **Middle Clock (`52px` condensed + `14px` sec + Date)** | `DigitalNumImage` (`Shape="32"`) for `HH`, `MM`, `SS`, `Month`/`Day` + `Image` `:` colon + `WeekIcon` (`1001`) | `0811`, `1011`, `1811`, `1012`, `1812`, `2012` |
| **Middle Right Telemetry** (`Steps` + BuckMe `b` arc ring; `BPM` + Wallet arc ring) | `2×` `DigitalNumImage` (`Shape="32"`, `Alignment="2"` right-aligned) + `2×` `CircleProgressPlus` (`Shape="42"`, `21×21`, `StartAngle="0"`, `EndAngle="360"`, `Butt_cap_ending_style_En="1"`) over static `b`/wallet disc sprites | Steps: `0821` + Ring `1021`<br>HR: `0822` + Ring `0841` |
| **Above-Map Header Card** (`LEONIDA · VICE BEACH` + crest watermark + 3 `21px` circular gauges) | `Shape="30"` pre-rendered dark translucent header card PNG + `3×` `CircleProgressPlus` (`Shape="42"`) over engine/fuel/boost center icons | Left `#34D399`: `0841` (Battery)<br>Mid `#34D399`: `1021` (Steps)<br>Right `#38BDF8`: `1023` (KCAL) |
| **Bottom Vice City Minimap** (`296×122`, `R=10`, top-edge `N`, weather circle, `HH:MM`, dual borderless cobalt-blue wanted overlay, pink GPS) | Base `Shape="30"` high-res Vice City matte charcoal map PNG + `Shape="31"` `ImageList` translucent cobalt-blue search circle overlay (keyed to `1022` / `0826`: `0`=clean map, `1–3`=dual concentric blue circles, `4–5`=full-zone) + `Shape="31"` weather icon (`3031`) + `DigitalNumImage` mini `HH:MM` + `Shape="30"` top-edge `N` badge | Map overlay: `1022` / `0826`<br>Weather: `3031`<br>Map clock: `0811`, `1011` |
| **AOD (`AOD\AOD.fprj`)** | Minimal `#000000` canvas, thin outline/light-weight `DigitalNumImage` `HH` / `MM`, `2px` `#F486B6` bar, micro date (`<= 8%` OPR) | `0811`, `1011`, `1012`, `1812` |

---

## 5. Phase 1 Smoke Build Verification

- **Source:** `smoke\GTA6_Smoke.fprj` + `smoke\AOD\AOD.fprj`
- **Command:** `build_watchface.py smoke\GTA6_Smoke.fprj`
- **Result:**
  - `smoke\output\GTA6_Smoke.bin` (`21,712` bytes)
  - `smoke\output\GTA6_Smoke.info`: `<FaceInfo ID="1340923058" Type="1" Size="1875887" DeviceType="1" Title="GTA6_Smoke" DeviceVersion="7.1.0" DeciceTypeName="MiBand9Pro" />`
  - Compiler output: `Watchface: GTA6_Smoke.bin is ready` · `No Errors` · Exit code `0`.
