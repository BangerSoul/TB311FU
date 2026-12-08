# TB311FU — Lenovo Tab (`TB311FU` / `poplar`) LineageOS 21.0 Bringup & Research Hub

Project hub containing hardware reverse-engineering documentation, bootloader unlock tooling, brick recovery analysis, and end-to-end verification tests for the **Lenovo Tab (`TB311FU` / `poplar`)**.

---

## Hardware & Firmware Baseline

| Component | Specification |
|---|---|
| **Device / Market Name** | Lenovo TB311FU (`Lenovo Tab`) |
| **Codename / Board** | `poplar` (`poplar_row_wifi`) / `tb8786p1_64_k66` (`tc422` base) |
| **SoC / CPU** | MediaTek MT8786 / Helio G85 (`MT6768` family) — 2x Cortex-A75 @ 2.0 GHz + 6x Cortex-A55 @ 1.8 GHz |
| **GPU** | ARM Mali-G52 2EEMC2 @ ~950 MHz (Bifrost v7) |
| **ABI / IPC** | Pure 64-bit ARMv8.2-A (`arm64-v8a`), 64-bit Binder IPC |
| **Display & Audio** | 10.1" 1920x1200 IPS LCD (60 Hz, PWM floor `>= 48`); dual stereo speakers (`aw883xx` Smart PA) |
| **Kernel Baseline** | Linux `6.6.82` GKI 2.0 (`6.6.82-android15-8-g076ac12bde16-ab13715361-4k`, 4 KB pages) |
| **Boot & Partitioning** | Android Boot Header v4 (`boot` 32 MiB, `init_boot` 8 MiB, `vendor_boot` 64 MiB w/ embedded recovery, `dtbo` 8 MiB); Virtual A/B with 54 physical eMMC partitions and 11.00 GiB (`11,811,160,064` B) dynamic `super` (14 EROFS logical partitions) |
| **Stock ROM Baseline** | `ZUI 17.5.36.417` (`36.417.260709W`, `BP2A.250605.031.A3`, SPL `2025-09-05`; initial partition-layout research captured on `17.5.36.508`) |

---

## Bringup Repository Ecosystem

The LineageOS bringup trees for `poplar` live across four dedicated GitHub repositories under [`BangerSoul`](https://github.com/BangerSoul):

| Repository | Workspace Path | Branch | Scope |
|---|---|---|---|
| [`BangerSoul/android_device_lenovo_poplar`](https://github.com/BangerSoul/android_device_lenovo_poplar) | `device/lenovo/poplar` | `lineage-21.0` | Device tree (`BoardConfig.mk`, `device.mk`, `lineage_poplar.mk`, `recovery.fstab`, `rootdir/`, `configs/`, `overlay/`, `sepolicy/`) |
| [`BangerSoul/proprietary_vendor_lenovo_poplar`](https://github.com/BangerSoul/proprietary_vendor_lenovo_poplar) | `vendor/lenovo/poplar` | `lineage-21.0` | Proprietary vendor blobs (`proprietary-files.txt`, `poplar-vendor.mk`, `BoardConfigVendor.mk`, `Android.mk`, `Android.bp`, `proprietary/`) |
| [`BangerSoul/android_kernel_lenovo_poplar`](https://github.com/BangerSoul/android_kernel_lenovo_poplar) | `kernel/lenovo/poplar` | `lineage-21.0` | Linux 6.6.82 GKI 2.0 `tb311fu_defconfig`, hardware patches (backlight clamp, `rfkill` export), and `tools/assemble_boot_vector.py` |
| [`BangerSoul/local_manifests_poplar`](https://github.com/BangerSoul/local_manifests_poplar) | `.repo/local_manifests` | `lineage-21.0` | Android `repo` local manifest (`poplar.xml`) wiring device, vendor, kernel, and LineageOS MediaTek HAL/SEPolicy dependencies |

---

## Documentation & Guides

| Document | Description |
|---|---|
| [`TB311FU_TECHNICAL_RESEARCH.md`](TB311FU_TECHNICAL_RESEARCH.md) | Empirical hardware specification, cryptographic stock image inventory, complete 54-partition eMMC layout, dynamic `super` geometry, sibling devices, and hardware quirks |
| [`BOOTLOADER_UNLOCK_GUIDE.md`](BOOTLOADER_UNLOCK_GUIDE.md) | End-to-end Little Kernel (`lk.img`) bootloader unlocking procedure using `Bootloader_SN_Part1` / `Bootloader_SN_Part2` and `sn.img` |
| [`BRICK_RECOVERY_AND_RELOCKING.md`](BRICK_RECOVERY_AND_RELOCKING.md) | Soft vs. hard brick recovery workflows (Fastboot/Fastbootd, `mtkclient` BROM, SP Flash Tool `Download Only`), `seccfg` architecture, and relocking trigger prevention |
| [`TEST_INFRA.md`](TEST_INFRA.md) | 4-tier opaque-box E2E verification suite architecture (116 Python tests across Tiers 1–4 + 5-stage M1 empirical verifier) |
| [`TEST_READY.md`](TEST_READY.md) | Test execution checklist, feature coverage matrix, and canonical runner invocations |

---

## Tooling & Test Suite

- **`generate_sn_token.py`**: Generates the exact 356-byte Little Kernel unlock token (`sn.img`) from `Bootloader_SN_Part1` and `Bootloader_SN_Part2` (supports positional args, `-1`/`-2`/`-o` flags, `--auto` fastboot detection, and interactive mode).
  *(The included [`sn.img`](sn.img) at the repository root is a synthetic 356-byte test fixture used by the E2E boundary test suite.)*
- **`run_e2e_tests.ps1` / `tests/run_e2e_tests.ps1`**: PowerShell wrappers invoking [`tests/e2e/run_tests.py`](tests/e2e/run_tests.py) (pure Python standard library, zero external dependencies).
- **`tests/verify_m1_research.ps1`**: Empirical verifier validating stock ROM file hashes, Boot Header v4 structs, EROFS magics, verbatim kernel release string, and 54-partition BROM log concordance.

### Running Verification Locally

```powershell
# Run the full 4-tier E2E test suite
powershell -ExecutionPolicy Bypass -File tests\run_e2e_tests.ps1 -All -Format summary

# Strict mode (treats missing downstream deliverables as failures instead of skips)
powershell -ExecutionPolicy Bypass -File tests\run_e2e_tests.ps1 -All -Strict

# Run empirical M1 stock ROM & 54-partition concordance checks
powershell -ExecutionPolicy Bypass -File tests\verify_m1_research.ps1
```

---

## Quickstart: LineageOS Sync & Build

```bash
mkdir -p ~/android/lineage && cd ~/android/lineage
repo init -u https://github.com/LineageOS/android.git -b lineage-21.0 --git-lfs
git clone https://github.com/BangerSoul/local_manifests_poplar.git -b lineage-21.0 .repo/local_manifests
repo sync -c -j$(nproc) --force-sync --no-clone-bundle --no-tags

source build/envsetup.sh
lunch lineage_poplar-userdebug
# Vanilla build:
m bacon
# Or with MindTheGapps 14 (`upsilon`) staged at vendor/gapps:
WITH_GAPPS=true m bacon
```

See [`local_manifests_poplar`](https://github.com/BangerSoul/local_manifests_poplar) and [`android_device_lenovo_poplar`](https://github.com/BangerSoul/android_device_lenovo_poplar) for inline kernel source vs. prebuilt GKI fallback and MindTheGapps integration instructions.

---

## Maintainer & Credits

- **Maintainer:** Azmathulla Shaik ([@BangerSoul](https://github.com/BangerSoul))
- **Credits:**
  - The LineageOS Project (`lineage-21.0`, `android_hardware_mediatek`, `android_device_mediatek_sepolicy_vndr`)
  - The Android Open Source Project (AOSP) & Linux Kernel / Android Common Kernel (GKI 2.0) contributors
  - Lenovo Group Limited & MediaTek Inc. (TB311FU stock firmware, HALs, and GPL kernel source)
  - MindTheGapps (`vendor_gapps` `upsilon` for optional Android 14 GApps builds)

---

## Key Platform Invariants & Safety Warnings

1. **LK 32 MiB Boot Vector Invariant**: `boot.img` must be padded to exactly `33,554,432` bytes with OEM VBMeta at `0xDE3000` (`14,561,280`) and AVB footer at `0x1FFFFC0` (`33,554,368`), assembled via `assemble_boot_vector.py` to avoid a 2-second Orange State bootloop.
2. **Embedded Recovery in `vendor_boot`**: There is no dedicated physical `recovery` partition; recovery lives in `vendor_boot.img` Ramdisk Table Entry 1 (`type=2`, `"recovery"`).
3. **Wi-Fi GKI Module Symbols & Backlight Floor**: `wlan_drv_gen4m_6768.ko` requires `CONFIG_RFKILL=m` (`rfkill_set_states` exported) and `CONFIG_CRYPTO_LIB_ARC4`; `pwm_bl.c` must clamp active PWM duty cycles `>= 48` to avoid 0-nit display blackout.
4. **Never Erase Calibration or Format `seccfg` Accidentally**: Never wipe `nvram`, `nvdata`, `protect1`, `protect2`, or `proinfo`. Avoid LMSA / `Rescue.cmd` / `FIRMWARE_UPGRADE` / `FormatAll` when preserving an unlocked state — see [`BRICK_RECOVERY_AND_RELOCKING.md`](BRICK_RECOVERY_AND_RELOCKING.md).
