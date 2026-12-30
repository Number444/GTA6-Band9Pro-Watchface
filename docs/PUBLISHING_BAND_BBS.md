# Publishing Checklist — 米坛社区 (BandBBS) · AstroBox · GitHub Releases

Before publishing any `.bin` watchface package publicly, complete every verification item below.

---

## 1. Pre-Publish Quality & Hardware Gate
- [ ] **HTML Spec Sign-Off:** Final visual & state-machine approval on `preview/gta6-watchface-preview.html`
- [ ] **Target Device:** `Mi Band 9 Pro` (`DeviceType="367"`, `336×480`, `Radius="28"`)
- [ ] **Binary Size:** Compiled `.bin` well below `1,875,887` bytes (`Compiler.exe` `.info` ceiling); target `< 800 KB` for reliable BLE transfer
- [x] **AOD On-Pixel Ratio (OPR):** Measured `<= 10%` on pure `#000000` canvas (`v1.2.1` measured: `2.30%`)
- [ ] **Real Hardware Verification:** Flashed & tested on an actual Xiaomi Smart Band 9 Pro (wake animation, AOD transition, HR/Stress/Steps/Battery data updates, tap override & 15s auto-return if Lua build)

---

## 2. 米坛社区 (BandBBS) Submission Rules
- **Section (版块):** **小米手环 9 Pro → 表盘资源 (Watchfaces)**
- **Title Format:**
  - Include device tag + style + version/features, e.g.:
    `[小米手环9 Pro] GTA 6 Vice HUD 实机1:1复刻 | 动态通缉星/双圆雷达/AOD`
- **Preview Screenshots (实机效果图规则):**
  - Include **actual watch/real-screen photos or verified real-render captures** matching the exact `.bin` layout (do **not** upload misleading Photoshop mockups that differ from the compiled `.bin`).
  - Show at least: (1) Main screen (`#000000` OLED), (2) Wanted state showcase (`blue_circles` / `red_circles` / `red_zone`), and (3) AOD screen.
- **Resource Description:**
  - Clearly document data mappings (`Battery → Health`, `Steps → Stamina/BuckMe`, `KCAL → Focus/Boost`, `HR/Stress → Wanted Stars & Minimap Overlay`, `DND/BT/Charge → 3 Red Heat Badges`).
  - Note firmware version tested and installation method.
- **Review Turnaround:** Allow **~48 hours** for community moderator review before public visibility (avoid duplicate submissions during review).

---

## 3. AstroBox & GitHub Releases Distribution

### GitHub Releases
1. Tag release (e.g. `v1.2.1`) after final `.bin` sign-off.
2. Attach:
   - `GTA6_ViceCity_Band9Pro_v1.2.1.bin`
   - `SHA256SUMS.txt`
   - Clean `1x` preview PNGs (`336×480`; use `230×328` or `336×480` unframed for 表盘自定义工具 App, and Band 9 Pro framed previews for BandBBS)
3. Document firmware compatibility & changelog in release notes.

### AstroBox Install Flow (User-Facing Instructions)
1. Download the `.bin` watchface file to phone or PC.
2. Open **AstroBox**, **米坛社区 (BandBBS)**, or **表盘自定义工具** and connect **Xiaomi Smart Band 9 Pro** via BLE.
3. Select **Custom Watchface / 本地安装表盘 (.bin)** → pick `GTA6_ViceCity_Band9Pro_*.bin` → wait for BLE sync (`100%`) and automatic apply.
4. Keep at least 1 spare watchface slot free on the band before syncing.
