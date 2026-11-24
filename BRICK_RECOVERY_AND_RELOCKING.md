# Brick Recovery & Bootloader Relocking Analysis: Lenovo Tab (TB311FU / poplar)

**Target Device**: Lenovo Tab (`TB311FU` / `poplar`)  
**Device Codename**: `poplar` / `poplar_row_wifi`  
**Board / SoC Platform**: `tb8786p1_64_k66` — MediaTek MT8786 / Helio G85 (MT6768 family)  
**Stock ROM Baseline**: `TB311FU_ROW_OPEN_USER_M1457.5_W_ZUI_17.5.36.508_ST_261024` (Android 16, GKI 6.6.82)  
**Companion Documents**: [`TB311FU_TECHNICAL_RESEARCH.md`](TB311FU_TECHNICAL_RESEARCH.md), [`BOOTLOADER_UNLOCK_GUIDE.md`](BOOTLOADER_UNLOCK_GUIDE.md)

---

## 1. Executive Summary

When a Lenovo TB311FU with an **unlocked bootloader** enters a soft-bricked or hard-bricked state and requires stock firmware restoration, **whether the bootloader relocks depends entirely on the flashing tool, flashing mode, and partitions modified**:

1. **Fastboot / Fastbootd flashing does NOT relock the bootloader.** Little Kernel (`lk.img`) stores the lock state bitmap in physical eMMC Partition 24 (`seccfg`, start `0x0000000026000000`, size `8,388,608` bytes). Standard `fastboot flash` operations on `boot`, `init_boot`, `vendor_boot`, `dtbo`, `vbmeta`, and dynamic partitions (`system`, `vendor`, `product`, `system_ext`) never write to or erase `seccfg`.
2. **Lenovo Rescue and Smart Assistant (LMSA / RSA) and SP Flash Tool in `FIRMWARE_UPGRADE` or `Format All + Download` mode DO relock the bootloader.** Direct inspection of `flash.xml` in the official TB311FU stock ROM reveals `<scene>FIRMWARE_UPGRADE</scene>` paired with `<format ... auto-format="true" auto-format-flag="FormatAll" />`. Formatting `seccfg` clears its `SEC_CFG` header, forcing `lk.img` on next boot to execute `Initializing seccfg major NV` and `Initializing seccfg bak NV`, resetting `lock_state` to factory **LOCKED**.
3. **Relocking via fastboot (`fastboot flashing lock`, `fastboot oem lock-flash`, or `fastboot oem lock`) while any non-OEM image remains flashed causes an immediate Red State hard brick**, because locked LK enforces AVB 2.0 signature verification against OEM keys.
4. **Prevention is deterministic**: Use **LK Fastboot + Userspace Fastbootd** for soft bricks; for hard bricks requiring BROM recovery, use **SP Flash Tool strictly in `Download Only` mode** (with `seccfg` and calibration blocks unchecked) or **`mtkclient`** followed by `python mtk da seccfg unlock`.

---

## 2. Empirical Evidence: Bootloader Security State & `seccfg` Architecture

All findings in this analysis are derived directly from binary inspection of the local TB311FU stock ROM artifacts at:
`C:\ProgramData\RSA\Download\RomFiles\TB311FU_ROW_OPEN_USER_M1457.5_W_ZUI_17.5.36.508_ST_261024\TB311FU_ROW_OPEN_USER_M1457.5_W_ZUI_17.5.36.508_ST_261024\`

### 2.1 Physical `seccfg` Partition & LK Lock State Machine
From `BROM_DLL_V5.log` (lines 111–164, 54-partition GPT dump) and `image\lk.img` (1,296,256 bytes, SHA-256 `2E0D8EF9D35DA53766D7D9ECF7A6B1C6805C57395A3A99F16A05D0F6930555FD`):

- **Partition Identity**: Index **24**, Name **`seccfg`**, Linear Start Address **`0x0000000026000000`**, Physical Size **`8,388,608` bytes** (`0x00800000`, 8.0 MiB).
- **Stock Image Exclusion**: `BROM_DLL_V5.log` confirms `DL_HANDLE` maps `[24]: seccfg` with `m_enable(FALSE)` and no `seccfg.img` file exists inside `image\`.
- **LK `seccfg` Initialization & Lock Logic** *(verbatim strings extracted from `image\lk.img` at offsets `0x9aad4` and `0xc2700`–`0xc2800`)*:
  ```text
  SEC_CFG
  sbc:0x%x, sw sdl:0x%x , hw sbc: %d
  dump lock_state, 0x%x
  [%s] read seccfg fail, err:0x%x
  [%s] write seccfg fail, err:0x%x
  [%s][sec backup]
  [%s][sec restore]
  [%s] Initializing seccfg major NV
  [%s] Initializing seccfg bak NV
  ```
  **Mechanism**: `lk.img` reads `SEC_CFG` from both the primary (`major NV`) and backup (`bak NV`) regions of Partition 24 (`seccfg`). If `seccfg` has been formatted/zeroed by an eMMC format command, `read seccfg fail` occurs and LK automatically re-initializes `seccfg` to its factory default **LOCKED** state.

### 2.2 Verified Boot States in Stock `lk.img`
Extracted verbatim from `image\lk.img` (`0xaf700`–`0xaf980`):

| Boot State | LK Kernel Cmdline Flag | Triggers & Boot Behavior |
| :--- | :--- | :--- |
| **Green State** | `androidboot.verifiedbootstate=green` | Bootloader is **LOCKED** (`ro.boot.flash.locked=1`) and all AVB 2.0 chains (`vbmeta`, `boot`, `init_boot`, `vendor_boot`, `dtbo`, `super`) pass OEM cryptographic verification. Normal stock boot. |
| **Yellow State** | `androidboot.verifiedbootstate=yellow` | Bootloader is **LOCKED** with a valid custom AVB public key (`Your device has loaded a different operating system`). Requires user confirmation or aborts after 5 seconds if `Cannot get custom public key`. |
| **Orange State** | `androidboot.verifiedbootstate=orange` | Bootloader is **UNLOCKED** (`ro.boot.flash.locked=0`). Displays: *"Orange State: Your device has been unlocked and can't be trusted. Your device will boot in 5 seconds."* Allows booting custom ROMs, GSIs, custom `boot.img`, and `--disable-verity` `vbmeta`. |
| **Red State** | `androidboot.verifiedbootstate=red` | Bootloader is **LOCKED**, and AVB verification **FAILED** (`Your device has failed verification and may not... Please download %s image with correct signature or disable verified boot. Your device will reboot in 5 seconds.`). Results in an unbootable 5-second reboot loop (**Hard Brick via AVB Lockout**). |

### 2.3 Permanent Hardware DRM Side Effect (RPMB)
Unlocking the bootloader permanently updates hardware security state inside the Trusted Execution Environment (TEE, `tee_a`/`tee_b`) backed by the eMMC Replay Protected Memory Block (`/dev/block/mmcblk0rpmb`, 16 MiB). **Widevine DRM permanently downgrades from Level 1 (L1) to Level 3 (L3 / 480p max)** and is **not** restored by relocking the bootloader.

---

## 3. Brick Scenarios Classification on TB311FU

### 3.1 Flashing Domain Matrix

| Operational Layer | Entry Trigger / USB ID | Accessible Targets | Alters `seccfg`? |
| :--- | :--- | :--- | :--- |
| **LK Bootloader Fastboot** | `adb reboot bootloader` or `Power + Vol-` | Static physical partitions (`boot_a/b`, `init_boot_a/b`, `vendor_boot_a/b`, `dtbo_a/b`, `vbmeta*`, `lk_a/b`) | Only on explicit `fastboot oem unlock` / `fastboot flashing lock` / `fastboot oem lock-flash` |
| **Userspace `fastbootd`** | `fastboot reboot fastboot` (embedded in `vendor_boot.img` Entry 1) | Dynamic logical partitions inside `super` (`system`, `vendor`, `product`, `system_ext`, `*_dlkm`) | **Never** |
| **Preloader VCOM** | USB `VID: 0x0E8D`, `PID: 0x2000` | MediaTek DA handshake (if `preloader` intact) | Depends on SP Flash Tool scene |
| **MediaTek BootROM (BROM)** | Powered off + hold **[Vol+] + [Vol-]** while inserting USB-C (`VID: 0x0E8D`, `PID: 0x0003`) | Raw eMMC (`mmcblk0`, `mmcblk0boot0`, GPT, all 54 partitions) via DA or `mtkclient` SLA/DAA bypass | **Yes** if `FormatAll`/`FIRMWARE_UPGRADE` or `mtk da seccfg` is run |

### 3.2 Soft Brick Scenarios
A TB311FU is **soft-bricked** when the primary boot chain (`preloader` -> `tee_a` -> `lk_a`) remains intact and the device can still enter **LK Fastboot** or **Recovery / Fastbootd**, even if Android fails to boot:
1. **2-Second Orange State Reboot Loop (AVB Boot Vector Mismatch)**:
   - *Cause*: Flashing a custom `boot.img` that is not padded to exactly **33,554,432 bytes** (32 MiB) with OEM VBMeta at `0xDE3000` (2,432 bytes) and `AVBf` footer at `0x1FFFFC0` (verified in stock `boot.img`).
   - *Recovery*: Flash stock `boot.img` or a properly padded image via `assemble_boot_vector.py` in LK Fastboot.
2. **Broken Dynamic Partitions / GSI Bootloop**:
   - *Cause*: Flashing an incompatible GSI, corrupting `system_a`/`vendor_a`, or failing to disable AVB verification (`vbmeta`) on `super` logical partitions.
   - *Note*: Attempting `fastboot flash system_a system.img` in LK Fastboot fails with `FAILED (remote: 'This partition doesn't exist')` because LK does not parse `liblp` metadata; logical partitions must be flashed in **Fastbootd**.
3. **Missing `init_boot` / Mismatched `vendor_boot` Recovery**:
   - *Cause*: TB311FU uses Boot Header v4 (`boot.img` has 0-byte ramdisk; `init_boot.img` holds generic `/init`; `vendor_boot.img` Entry 1 holds `recovery` of size `17,616,261` bytes). There is **no physical `recovery` partition** in the 54-partition GPT. Flashing to a non-existent `recovery` partition fails or corrupts boot flow.

### 3.3 Hard Brick Scenarios
A TB311FU is **hard-bricked** when LK Fastboot and Recovery/Fastbootd are completely unreachable:
1. **Dead Bootchain / Black Screen (BROM-only)**:
   - *Cause*: Flashing an incompatible `preloader` (`mmcblk0boot0`), corrupting `lk_a`/`lk_b`, damaging `pgpt`, or power loss during low-level flashing.
   - *Symptoms*: No display backlight, no vibration, no fastboot. PC detects `MediaTek USB Port` (`VID: 0x0E8D`, `PID: 0x0003`) when holding **[Vol+] + [Vol-]**.
2. **Red State Lockout Brick**:
   - *Cause*: Executing `fastboot flashing lock`, `fastboot oem lock-flash`, or `fastboot oem lock` while any modified, rooted, or `--disable-verity` partition (`boot`, `init_boot`, `vendor_boot`, `dtbo`, `vbmeta`, `super`) is still installed.
   - *Symptoms*: LK displays `Red State: Your device has failed verification and may not...` and reboots every 5 seconds. Because the bootloader is now locked, `fastboot flash` is blocked until restored via BROM (`mtkclient` or SP Flash Tool).

---

## 4. Bootloader Relocking Triggers Analysis

### 4.1 Trigger 1 (Active Stock ROM Default): LMSA / SP Flash Tool `FIRMWARE_UPGRADE` & `FormatAll`
Direct inspection of `flash.xml` and `Rescue.cmd` inside the official TB311FU stock ROM directory provides definitive proof of why official Lenovo rescue relocks the bootloader:

- **`Rescue.cmd`** (81 bytes, SHA-256 `A01208CA16D93B9D7259C078C3D1DD5916028487D9DC17D336B0FBB2D30C5BC2`):
  ```cmd
  flash_tool.exe -i flash.xml -s %~dp0image\MT6768_Android_scatter.txt
  pause
  ```
- **`flash.xml`** (1,245 bytes, SHA-256 `875F3554884F5350EE03DB7F45B3CF878AED7D89EE817DF5072A6D5696501414`):
  ```xml
  <commands>
      <firmware-upgrade>
          <scene>FIRMWARE_UPGRADE</scene>
          <readback>
              <physical-readback is-physical-readback="false" />
          </readback>
          <format validation="false" physical="false" erase-flag="NormalErase" auto-format="true" auto-format-flag="FormatAll" />
          <da-download-all />
          ...
      </firmware-upgrade>
  </commands>
  ```

**Root Cause Chain**:
1. Lenovo Rescue and Smart Assistant (LMSA/RSA) and `Rescue.cmd` invoke SP Flash Tool (`flash_tool.exe` v5.2404.00) using `flash.xml`.
2. `flash.xml` forces `<scene>FIRMWARE_UPGRADE</scene>` with `auto-format="true"` and `auto-format-flag="FormatAll"`.
3. `FormatAll` formats physical eMMC partitions prior to `<da-download-all />`, erasing Partition 24 (`seccfg` at `0x26000000`).
4. Because `seccfg` no longer contains a valid `SEC_CFG` unlock record, `lk.img` executes `Initializing seccfg major NV` and `Initializing seccfg bak NV` (`0xc2700`) on first boot, restoring the factory **LOCKED** state (`ro.boot.flash.locked=1`, Green State).

### 4.2 Trigger 2: Flashing a Stock `seccfg.img` Binary
- In MediaTek scatter-based packages that include a prebuilt `seccfg.img`, writing `seccfg.img` to Partition 24 (`0x26000000`) directly overwrites the unlock bitmask with factory locked bytes.
- *TB311FU Observation*: `image\` in `TB311FU_ROW_OPEN_USER_M1457.5_W_ZUI_17.5.36.508_ST_261024` does **not** ship a `seccfg.img` file (confirmed in `BROM_DLL_V5.log`: `[24]: seccfg ... m_enable(FALSE)`). Thus, on TB311FU, **partition formatting via `FIRMWARE_UPGRADE` / `FormatAll`** (Trigger 1) is the mechanism that relocks the bootloader during LMSA/SP Flash Tool rescue.

### 4.3 Trigger 3: Fastboot Lock Commands (`fastboot flashing lock` / `fastboot oem lock-flash`)
- Binary inspection of `image\lk.img` (`0x9ff80`–`0xa00f0` and `0xa1a70`) confirms the following lock-related fastboot handlers exist in Little Kernel:
  - `flashing lock`
  - `oem lock-flash` (paired with `oem unlock-flash` and `oem unlock`)
  - Log strings: `lock success`, `lock_fail: set lock flag %d`.
- Executing any fastboot lock command explicitly writes the locked bitmask into `seccfg` and triggers a userdata wipe.
- **Catastrophic Risk**: Locking via fastboot while custom images or disabled `vbmeta` are present causes an immediate **Red State Hard Brick**.

### 4.4 Relocking Trigger Summary Matrix

| Flashing Method / Action | Touches `seccfg`? | Relocks Bootloader? | Safe for Modified Partitions? |
| :--- | :---: | :---: | :---: |
| **LK Fastboot (`fastboot flash ...`) + Fastbootd** | No | **NO** | Yes (Orange State) |
| **SP Flash Tool: `Download Only` (with `seccfg` unchecked)** | No | **NO** | Yes (Orange State) |
| **`mtkclient` (`python mtk w ...` omitting `seccfg`, + `seccfg unlock`)** | Explicitly unlocked | **NO** | Yes (Orange State) |
| **LMSA / RSA / `Rescue.cmd` (`FIRMWARE_UPGRADE` + `FormatAll`)** | Formatted (`NormalErase`) | **YES** | Only because all partitions are simultaneously replaced with signed stock |
| **SP Flash Tool: `Firmware Upgrade` or `Format All + Download`** | Formatted / Erased | **YES** | `Format All` also wipes `nvram`/`nvdata`/`protect1`/`protect2`/`proinfo` — **AVOID!** |
| **`fastboot flashing lock` / `oem lock-flash` / `oem lock`** | Writes locked flag | **YES** | **NO — Causes Red State Hard Brick unless 100% stock** |

---

## 5. How to Prevent Unintended Bootloader Relocking & Calibration Loss

1. **Never use LMSA / `Rescue.cmd` / `flash.xml` when you want to stay unlocked**: `flash.xml` hardcodes `FIRMWARE_UPGRADE` + `FormatAll`, which unconditionally resets `seccfg`.
2. **Never use `Format All + Download` in SP Flash Tool**: In addition to relocking `seccfg`, `Format All` wipes `nvram`, `nvdata`, `protect1`, `protect2`, `persist`, and `proinfo`, permanently destroying Wi-Fi/Bluetooth MAC addresses, RF calibration, and device serials.
3. **Prefer Fastboot + Fastbootd whenever LK Fastboot is accessible**: Fastboot commands cannot format or overwrite `seccfg` unless a lock command is explicitly sent.
4. **Use `Download Only` mode in SP Flash Tool**: When BROM/Preloader flashing is required, manually set the dropdown to **`Download Only`** and ensure `seccfg` (and all calibration partitions) are **unchecked**.
5. **Re-assert Unlock Bit in `mtkclient`**: After any BROM recovery write with `mtkclient`, execute `python mtk da seccfg unlock` before `python mtk reset`.
6. **Mandatory Pre-Recovery Calibration Backup**: Before writing any partitions in BROM mode, always dump `nvram`, `nvdata`, `protect1`, `protect2`, `proinfo`, `persist`, and `seccfg`.

---

## 6. Step-by-Step Safe Flashing Procedures (Unlocked Devices)

### 6.1 Procedure A: Soft-Bricked Unlocked Device (Fastboot + Fastbootd)
Use this procedure whenever the tablet reaches LK Fastboot (`Power + Vol-` or `adb reboot bootloader`) or Recovery/Fastbootd. **Bootloader stays unlocked (`ro.boot.flash.locked=0`).**

> **Note on Stock `super.img`**: The stock ROM ships `super.img` (`7,101,656,360` bytes, Android sparse format `0xED26FF3A`), which contains all dynamic logical partitions. You can flash `super` directly in LK Fastboot (`fastboot flash super super.img`), OR flash individual unpacked logical images (`system_a`, `vendor_a`, `product_a`, `system_ext_a`, `vendor_dlkm_a`, `system_dlkm_a`, `odm_dlkm_a`) inside **Fastbootd**.

```bash
# 1. Boot into Little Kernel (LK) Fastboot
#    Hold [Power] + [Volume Down] while powered off, or run:
adb reboot bootloader
fastboot devices

# 2. Check active slot (typically 'a')
fastboot getvar current-slot
fastboot getvar unlocked   # Confirm: unlocked: yes

# 3. Flash static stock physical partitions to active slot (_a shown; use _b if active)
fastboot flash boot_a boot.img
fastboot flash init_boot_a init_boot.img
fastboot flash vendor_boot_a vendor_boot.img
fastboot flash dtbo_a dtbo.img
fastboot flash lk_a lk.img

# 4. Flash AVB metadata (keep verification enabled for pure stock, OR disable for custom OS)
#    For pure stock restoration:
fastboot flash vbmeta_a vbmeta.img
fastboot flash vbmeta_system_a vbmeta_system.img
fastboot flash vbmeta_vendor_a vbmeta_vendor.img
#    (If flashing a custom GSI/ROM instead of stock, use:
#     fastboot --disable-verity --disable-verification flash vbmeta_a vbmeta.img)

# 5A. Option 1 — Flash full stock sparse super.img in LK Fastboot:
fastboot flash super super.img

# 5B. Option 2 — Flash individual unpacked logical partitions via Fastbootd:
#     (Mandatory for custom ROM / GSI images; LK rejects 'fastboot flash system_a')
fastboot reboot fastboot
fastboot flash system_a system.img
fastboot flash system_ext_a system_ext.img
fastboot flash product_a product.img
fastboot flash vendor_a vendor.img
fastboot flash vendor_dlkm_a vendor_dlkm.img
fastboot flash system_dlkm_a system_dlkm.img
fastboot flash odm_dlkm_a odm_dlkm.img

# 6. Wipe userdata (if switching OS or clearing bootloop)
fastboot -w
# Note: If 'fastboot -w' fails with "File system type raw not supported",
# select "Wipe data / Factory reset" in Recovery UI using Volume/Power buttons.

# 7. Reboot (bootloader remains UNLOCKED in Orange State)
fastboot reboot
```

---

### 6.2 Procedure B: Hard-Bricked Unlocked Device via `mtkclient` (BROM Mode)
Use this procedure when Fastboot/Fastbootd is unreachable (black screen, Red State lockout, corrupted `lk`, or damaged `preloader`). **Bypasses SLA/DAA and keeps bootloader unlocked.**

```bash
# 1. Power off the tablet completely (hold Power for 15+ seconds).
# 2. Hold [Volume Up] + [Volume Down] simultaneously and connect USB-C cable.
#    Verify BROM enumeration on host: MediaTek USB Port (VID: 0x0E8D, PID: 0x0003).

# 3. MANDATORY FIRST STEP — Backup critical calibration & security partitions:
python mtk r nvram,nvdata,protect1,protect2,proinfo,seccfg,persist backup_security/

# 4. Flash stock bootchain and system images from stock ROM 'image/' directory
#    (NEVER include nvram, nvdata, protect1, protect2, proinfo, or seccfg here):
python mtk w boot_a,init_boot_a,vendor_boot_a,dtbo_a,vbmeta_a,vbmeta_system_a,vbmeta_vendor_a,lk_a,tee_a,super ^
  boot.img,init_boot.img,vendor_boot.img,dtbo.img,vbmeta.img,vbmeta_system.img,vbmeta_vendor.img,lk.img,tee.img,super.img

# 5. If preloader was corrupted, also flash preloader to Boot Partition 1:
# python mtk w preloader preloader_tb8786p1_64_k66.bin

# 6. Explicitly assert bootloader UNLOCK state in Partition 24 (seccfg):
python mtk da seccfg unlock

# 7. Wipe userdata/metadata if switching from custom ROM back to stock:
python mtk e userdata,metadata

# 8. Reset and reboot device:
python mtk reset
```

**Expected Outcome**: The tablet recovers from hard brick, boots stock ZUI 17.5 (Android 16) in **Orange State**, and preserves `ro.boot.flash.locked=0` (`unlocked: yes`).

---

### 6.3 Procedure C: Hard-Bricked Unlocked Device via SP Flash Tool (`Download Only` Mode)
Use this procedure if using the stock MediaTek SP Flash Tool v5.2404.00 (`flash_tool.exe`) instead of `mtkclient`.

1. Extract `SP_Flash_Tool_V5.24_TB311.zip` or launch `flash_tool.exe` (v5.2404.00) from the stock ROM folder. **Do NOT run `Rescue.cmd`** (which invokes `flash.xml` and `FormatAll`).
2. In SP Flash Tool GUI:
   - **Download-Agent**: Select `MTK_AllInOne_DA.bin` (634,880 bytes).
   - **Scatter-loading File**: Select `image\MT6768_Android_scatter.txt`.
   - **Authentication File**: Select `auth_sv5.auth` (2,272 bytes).
3. **CRITICAL**: Set the flashing mode dropdown strictly to **`Download Only`**.
   - **NEVER** select `Firmware Upgrade` (triggers `FormatAll` -> relocks `seccfg`).
   - **NEVER** select `Format All + Download` (erases `seccfg` + destroys RF/MAC calibration).
4. Inspect the partition list and confirm that `seccfg` (Partition 24) and all protected calibration partitions (`nvram`, `nvdata`, `protect1`, `protect2`, `proinfo`, `persist`) remain **unchecked**.
5. Click **Download**, power off the tablet completely, hold **[Volume Up] + [Volume Down]**, and plug in the USB-C cable to trigger BROM (`VID: 0x0E8D`, `PID: 0x0003`).
6. Wait for the green **Download Ok** dialog. Disconnect USB and power on. The bootloader remains **unlocked**.

---

### 6.4 Procedure D: Recovering After LMSA / `Rescue.cmd` Relocked the Bootloader
If Lenovo Rescue and Smart Assistant (LMSA) or `Rescue.cmd` was already executed:
- **Why it did not Red-State brick**: Because `FIRMWARE_UPGRADE` simultaneously flashed 100% signed OEM images (`boot.img`, `init_boot.img`, `vendor_boot.img`, `dtbo.img`, `vbmeta*.img`, `super.img`), AVB verification passes in Green State and boots cleanly into stock ZUI 17.5.
- **How to safely re-unlock**:
  1. Complete stock Android setup -> **Settings -> About Tablet** -> tap **Build Number** 7 times.
  2. **Settings -> System -> Developer Options** -> enable **OEM Unlocking** and **USB Debugging**.
  3. Boot into Fastboot: `adb reboot bootloader`.
  4. Generate the 356-byte token via `generate_sn_token.py`:
     ```bash
     python generate_sn_token.py --auto -o sn.img
     ```
  5. Flash and unlock:
     ```bash
     fastboot flash unlock sn.img
     fastboot oem unlock
     ```
     Confirm on screen with **Volume Up** (see [`BOOTLOADER_UNLOCK_GUIDE.md`](BOOTLOADER_UNLOCK_GUIDE.md)).

---

## 7. Critical Partition Safety Matrix

| Index | Partition | Linear Start Addr | Size (Bytes) | Protection Rule | Consequence of Erasing / Overwriting |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **20** | `nvdata` | `0x000000001DA22000` | 67,108,864 | **NEVER ERASE** | Corrupts runtime Ext4 NVRAM calibration |
| **21** | `persist` | `0x0000000021A22000` | 50,331,648 | **BACKUP FIRST** | Loses sensor calibration (`als_cali`) |
| **22** | `protect1` | `0x0000000024A22000` | 8,388,608 | **NEVER ERASE** | Destroys protected radio/TEE records |
| **23** | `protect2` | `0x0000000025222000` | 14,540,800 | **NEVER ERASE** | Destroys protected radio/identity records |
| **24** | `seccfg` | `0x0000000026000000` | 8,388,608 | **SECURITY BITMAP** | Formatting resets `SEC_CFG` -> **relocks bootloader** |
| **37** | `proinfo` | `0x0000000037A00000` | 3,145,728 | **NEVER ERASE** | Wipes factory serial number, barcode, SKU |
| **39** | `nvram` | `0x0000000039700000` | 67,108,864 | **NEVER ERASE** | Permanently destroys Wi-Fi/BT MACs & RF tables |
