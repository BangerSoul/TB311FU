# Technical Research & Hardware Architecture Specification: Lenovo Tab (TB311FU / Poplar)

**Document Version**: 1.0.1  
**Target Device**: Lenovo TB311FU (`ro.config.lgsi.market_name=Lenovo Tab`)  
**MediaTek Board / Project**: `tb8786p1_64_k66` (Base Project: `tc422`)  
**Internal Device Codename**: `poplar` / `poplar_row_wifi`  
**SoC Platform**: MediaTek MT8786 / Helio G85 (MT6768 / MT6769 Family)  
**Kernel Architecture**: Linux 6.6.82 Generic Kernel Image (GKI 2.0), Pure 64-bit Userspace  
**Partition Scheme**: Android Virtual A/B (VAB) with 54 Physical Partitions & 11.00 GiB Dynamic `super` Partition  

---

## Table of Contents
1. [Executive Summary & Device Identification](#1-executive-summary--device-identification)
2. [Hardware Architecture & Subsystem Specifications](#2-hardware-architecture--subsystem-specifications)
3. [SoC Architecture, Userspace ABI & Kernel Infrastructure](#3-soc-architecture-userspace-abi--kernel-infrastructure)
4. [Complete 54-Partition Physical Storage Layout](#4-complete-54-partition-physical-storage-layout)
5. [Dynamic Super Partition Architecture & File Layout](#5-dynamic-super-partition-architecture--file-layout)
6. [Bootloader Architecture & Cryptographic Unlocking Procedures](#6-bootloader-architecture--cryptographic-unlocking-procedures)
7. [Factory Flashing Protocols & Tooling Architecture](#7-factory-flashing-protocols--tooling-architecture)
8. [Sibling Ecosystem, Reference Repositories & Platform Quirks](#8-sibling-ecosystem-reference-repositories--platform-quirks)

---

## 1. Executive Summary & Device Identification

The Lenovo TB311FU is an entry-tier multimedia tablet manufactured by Lenovo and powered by the MediaTek Helio G85 (MT8786 / MT6768 platform family). Verified stock system properties (`image\build.prop`) identify its commercial retail branding as **`Lenovo Tab`** (`ro.config.lgsi.market_name=Lenovo Tab`), distinguishing it from its sibling models **Lenovo Tab M11 (`TB330FU` / `barley`)** (11" 90 Hz, 7,040 mAh, quad speakers) and **Lenovo Tab M9 (`TB310FU` / `tc422`)**.

Internally, the board and firmware are tracked under the MediaTek BSP board name `tb8786p1_64_k66` derived from base project `tc422`. In software repositories and Android system properties, the device codename is strictly designated as **`poplar`** (or **`poplar_row_wifi`** for the Rest-of-World Wi-Fi SKU).

### 1.1 Local Factory Stock ROM Artifacts
The official factory stock ROM package was discovered, verified, and analyzed directly from the host system environment:
- **Root Directory**:  
  `C:\ProgramData\RSA\Download\RomFiles\TB311FU_ROW_OPEN_USER_M1457.5_W_ZUI_17.5.36.508_ST_261024\TB311FU_ROW_OPEN_USER_M1457.5_W_ZUI_17.5.36.508_ST_261024\`
- **Subdirectory Containing Flashable Images**:  
  `...\image\`
- **Packaging Format**: Factory MediaTek SP Flash Tool distribution accompanied by official Download Agent (`MTK_AllInOne_DA.bin`), authentication signature (`auth_sv5.auth`), automation batch script (`Rescue.cmd`), flash sequence configuration (`flash.xml`), and partition scatter map (`MT6768_Android_scatter.txt`).
- **Original Archive Size**: `5,901,635,013` bytes (~5.90 GB)
- **Official Download Origin**: Lenovo Rescue and Smart Assistant (RSA / LMSA v7.x CDN repository: `https://rsddownload-secure.lenovo.com/TB311FU_ROW_OPEN_USER_M1457.5_W_ZUI_17.5.36.508_ST_261024.zip`)

### 1.2 Extracted Device Identification & Build Properties
Extracted directly from `image\build.prop` (12,669 bytes, SHA256: `43E4A3AE171DA1159DD54A4FF5BB8F63C1225E9C823161EF9A5B6D6792F83B2A`):

| Property Key | Verified Value | Description / Context |
| :--- | :--- | :--- |
| `ro.product.system.device` | `TB311FU` | Canonical hardware device identifier |
| `ro.product.system.name` | `TB311FU` | Product release name |
| `ro.product.system.model` | `mssi_t_64_cn_armv82_wifi` | MediaTek software system integration model string |
| `ro.product.cpu.abi` | `arm64-v8a` | Primary 64-bit Application Binary Interface (ABI) |
| `ro.system.product.cpu.abilist` | `arm64-v8a,armeabi-v7a,armeabi` | Complete supported CPU execution ABIs |
| `ro.system.product.cpu.abilist64` | `arm64-v8a` | Supported 64-bit architecture list |
| `ro.config.lgsi.market_name` | `Lenovo Tab` | Commercial retail product branding |
| `ro.config.lgsi.cpuinfo` | `MediaTek Helio G85` | Commercial SoC branding string |
| `ro.build.display.id` | `TB311FU_ROW_OPEN_USER_M1457.5_W_ZUI_17.5.36.508_ST_261024` | Complete stock build display version |
| `ro.system.build.version.release` | `16` | Operating system baseline: Android 16 |
| `ro.system.build.version.sdk` | `36` | Android SDK level: 36 (Android 16 API) |
| `ro.build.id` | `BP2A.250605.031.A3` | Android Open Source Project (AOSP) build ID |
| `ro.system.build.version.incremental` | `508` (`ro.config.lgsi.fp.incremental=36.508.261024W`) | Lenovo internal incremental build tracker (`ro.build.version.incremental=TB311FU_ROW_OPEN_USER_M1457.5_W_ZUI_17.5.36.508_ST_261024`) |
| `ro.build.date` | `Sat Oct 24 02:29:30 CST 2026` | Build compilation timestamp (UTC: `1792780170`) |
| `ro.build.version.security_patch` | `2026-10-05` | Android SPL security patch level |
| `ro.system.build.fingerprint` | `alps/TB311FU/TB311FU:16/BP2A.250605.031.A3/36.508.261024W:user/release-keys` | Complete system cryptographic build fingerprint |
| `ro.config.lgsi.sw.version` | `TB311FU_RF01_261024` | Factory radio / software baseline revision |
| `ro.com.zui.version` | `17.5` | Lenovo ZUI skin revision |
| `ro.treble.enabled` | `true` | Project Treble HAL compatibility compliance |
| `ro.llndk.api_level` | `202504` | Vendor NDK / Low-Level NDK compliance level |
| `ro.mediatek.version.release` | `alps-mp-b0.mp1.rc-V3_lenovo.cla.b0mp1rc.tb8781p1.64_P5` | MediaTek BSP release tracking code |
| Codename Source Attribution | `# from device/lenovo/poplar_row_wifi/system.prop` | Explicit evidence of `poplar_row_wifi` tree source |

### 1.3 Cryptographic Hash & Byte-Exact Image Inventory
The following inventory documents all core partition images and tools included within the official stock ROM package:

| Image / File Name | Exact Size (Bytes) | MD5 Checksum | SHA-256 Checksum |
| :--- | :--- | :--- | :--- |
| `boot.img` | 33,554,432 | `CEE2ED814E1C42A3908C1715AAFDAD0B` | `0242C3C915C64099AD3579A6F0A52E085B43046A7C3649CA85F5605129A24E44` |
| `vendor_boot.img` | 67,108,864 | `6D5FD66E1AF6881C1B8EA020F2336E7F` | `4FCBA71561E081D4C7A9AC48A81D2A8C0D1F4876A90818A1978779E55989CF31` |
| `init_boot.img` | 8,388,608 | `4123694D00719BAABF99DEC48EB4B2A8` | `01032C01BAB741CE7BE595D4781EE5B07948E46464EAA82779755A510FE28330` |
| `dtbo.img` | 8,388,608 | `46B4A58FDDFD633C9BB3FA6EEFF59424` | `1ED093A36B0D61096D9E89CEFFB70DE91389967548DA91BB40DCD20F7872F1C1` |
| `vbmeta.img` | 12,288 | `A9A508D11385D2D2CB662454B8B4D8E3` | `84F1E11FDD0D3FBE89649696FCFE48344E3ECD9630EC998C67AB0DB141EEA645` |
| `vbmeta_system.img` | 4,096 | `BB6B99822BFE941D1203649C8019DB8F` | `7110B4E47D91D68F322A023C05BACE1F74190BE4920C7BD56C9BA1E75C5AA613` |
| `vbmeta_vendor.img` | 4,096 | `BA567AB2800F0CD92D0A91E9EDF3D3EF` | `BA7C641BEA9F6F6CB3A2BE68DF0D2F71B63E52F9518604AC9416DE6CF5B63B39` |
| `super.img` (sparse) | 7,101,656,360 | `F9342FB564FBAECAF7E53B1A30E556CC` | `EF6146B5827918E4D70EE07D3E564582229E2D8F948458C79EC538328F4BF1E1` |
| `super_empty.img` | 5,288 | `08A6395B78CE1B2D3BD6088870644203` | `7B9911B7867CCD02311E1C84F9F7A4D71B21548E84A0F25E57998E87AC2B0663` |
| `system_dlkm.img` | 7,307,264 | `7D87B8DFBA2B4106B2C17A3AE31642C1` | `9E27C04546AF6A5FD70281FB1A38ABA0E50E61A41ACC1F9B541534D9A0CD22FB` |
| `vendor_dlkm.img` | 12,480,512 | `924453AEFB6297F1F0B31A8DE58B6908` | `928482362A790D23E8179559D2F7E8C7AF0E1F4217052B8423418503BF3E83D4` |
| `odm_dlkm.img` | 348,160 | `3D3362E84F9BCB3C0731B75909532925` | `9BFEF58061C6141CCCCB4D24445C54E39C6407CF348DE4D27CC3B0A710C9E6A8` |
| `lk.img` | 1,296,256 | `028170FFEEBA33E4513F6A9C03DB3136` | `2E0D8EF9D35DA53766D7D9ECF7A6B1C6805C57395A3A99F16A05D0F6930555FD` |
| `preloader_tb8786p1_64_k66.bin`| 330,648 | `1698CA836D3AE43264827C6D69644F30` | `11F26DCC1AD4F36401FA05825893E8EA59CE56146C63F5B27991CBAB13CEEFEF` |
| `logo.bin` | 3,873,792 | `DAE5656130575D12DA18576B4741BEE2` | `9BF33E86BB16C0A8218B31B5A58B5222BB1DD9E824AF15331017433A70B7EC22` |
| `flash.xml` | 1,245 | `EEF1485608599F85E3B790028895C029` | `875F3554884F5350EE03DB7F45B3CF878AED7D89EE817DF5072A6D5696501414` |
| `Rescue.cmd` | 81 | `30BCD8995188F0B291671F72E7200C5D` | `A01208CA16D93B9D7259C078C3D1DD5916028487D9DC17D336B0FBB2D30C5BC2` |
| `SP_Flash_Tool_V5.24_TB311.zip`| 41,305,601 | `CEDDE80F1F6E7369DB591A453B1B13D7` | `6CF0148741734E2BF94E77FB9DB3BEB9DA7EB8DA7AC65CFB209E90CE697EA9BC` |

---

## 2. Hardware Architecture & Subsystem Specifications

```
+---------------------------------------------------------------------------------------+
|                                    LENOVO TB311FU                                     |
+---------------------------------------------------------------------------------------+
|  SoC: MediaTek Helio G85 (MT8786V / MT6768 family)                                    |
|  CPU: 2x Cortex-A75 @ 2.0 GHz (Performance) + 6x Cortex-A55 @ 1.8 GHz (Efficiency)     |
|  GPU: ARM Mali-G52 2EEMC2 @ ~950 MHz (Bifrost v7, Panfrost Open-Source DRM)           |
|  RAM: 4 GB LPDDR4X (Dual-Channel 16-bit up to 1800 MHz, Base: 0x40000000 / 0x50000000)|
|  Storage: 64GB / 128GB eMMC 5.1 (MSDC_0) + MicroSDXC up to 1 TB                      |
+-------------------------------------------+-------------------------------------------+
| Display:                                  | Audio:                                    |
| - 10.1" 1920x1200 WUXGA IPS LCD (16:10)   | - Dual Stereo Speakers (2x, verified)     |
| - 4-lane MIPI DSI Interface               |   (MTK_AUDIO_NUMBER_OF_SPEAKER=2)         |
| - 400 nits, 60 Hz refresh rate            | - Smart PA (aw883xx / mt6660) + MT6358    |
+-------------------------------------------+-------------------------------------------+
| Wireless:                                 | Power & PMIC:                             |
| - MediaTek MT6631 / MT6635 Combo Chip     | - MediaTek MT6358 PMIC                    |
| - Wi-Fi 802.11 a/b/g/n/ac (2.4/5 GHz)     | - 5100 mAh Li-Ion / Li-Po Battery         |
| - Bluetooth 5.1 / 5.3 + GNSS (GPS/BDS)    | - USB-C Charging (15W)                    |
+-------------------------------------------+-------------------------------------------+
```

### 2.1 Central Processing Unit (CPU)
- **Architecture**: ARMv8.2-A (64-bit).
- **Cluster Topology**: Big.LITTLE heterogeneous multi-processing (HMP) configuration across two distinct power/performance complexes:
  - **Performance Cluster**: 2x ARM Cortex-A75 cores clocked up to **2.00 GHz** (2000 MHz). Equipped with 64 KiB L1 instruction cache, 64 KiB L1 data cache per core, and dedicated 256 KiB private L2 cache.
  - **Efficiency Cluster**: 6x ARM Cortex-A55 cores clocked up to **1.80 GHz** (1800 MHz). Equipped with 32 KiB L1 instruction cache, 32 KiB L1 data cache per core, and dedicated 128 KiB private L2 cache.
- **Shared DynamIQ Shared Unit (DSU)**: 1 MiB unified L3 cache shared across all 8 execution cores.
- **Microarchitecture Features**: Hardware virtualization (EL2), ARM TrustZone (EL3 Security Monitor), Cryptography Extensions (AES, SHA1, SHA2-256, PMULL), and Pointer Authentication (PAC).

### 2.2 Graphics Processing Unit (GPU)
- **Processor Model**: ARM Mali-G52 2EEMC2.
- **Microarchitecture**: ARM Bifrost (v7 architecture generation).
- **Engine Configuration**: 2 physical core complexes, each containing 2 Execution Engines (EE), providing 4 execution engines total with 32 FMA (Fused Multiply-Add) execution lanes.
- **Clock Frequency**: Rated up to **950 MHz**.
- **Supported APIs**:
  - OpenGL ES 1.1, 2.0, 3.0, 3.1, 3.2 (Exposed via `ro.opengles.version=196610` -> OpenGL ES 3.2).
  - Vulkan 1.0, 1.1 (Khronos certified).
  - OpenCL 2.0 Full Profile.
  - Android Neural Networks API (NNAPI) 1.2 / 1.3 acceleration.
- **Open-Source Driver Compatibility**: Verified functional under the mainline open-source **Mesa Panfrost** driver stack on Linux distributions (`linux-lenovo-tb311fu`), supporting full DRM/KMS hardware rendering.

### 2.3 Memory Subsystem (RAM)
- **Capacity**: 4 GB (4,096 MiB) physical soldered memory.
- **Type**: LPDDR4X (Low Power Double Data Rate 4X).
- **Bus Architecture**: Dual-channel 16-bit memory bus (32-bit total system data path).
- **Bus Frequency**: Up to 1800 MHz (LPDDR4X-3600 data transfer rate).
- **Peak Bandwidth**: Theoretical throughput up to **14.9 GB/s**.
- **Physical DRAM Address Mapping**:
  - Memory Base (LK / UEFI Memory Map): `0x40000000` (Physical Memory Start).
  - Primary System RAM Segment: `0x50000000` to `0x140000000` (mapped in EDK2 `TB311FU.dsc`).

### 2.4 Mass Storage & Expansion
- **Primary Embedded Storage**: 64 GB or 128 GB eMMC 5.1 (`HW_STORAGE_EMMC`).
- **Storage Host Controller**: MediaTek MSDC_0 controller operating in HS400 mode (8-bit bus width, 200 MHz clock rate, Command Queuing enabled).
- **Storage Partitions**: Physical hardware partitions exposed by eMMC include Boot Partition 1 (`/dev/block/mmcblk0boot0`, 4 MiB, preloader), Boot Partition 2 (`/dev/block/mmcblk0boot1`, 4 MiB), RPMB (`/dev/block/mmcblk0rpmb`, 16 MiB, replay protected memory block for TEE keys), and User Data Area (`/dev/block/mmcblk0`, standard primary storage).
- **Removable Media**: Dedicated MicroSDXC card slot via MSDC_1 controller, supporting UHS-I (SDR104 mode up to 104 MB/s) with capacities up to **1 TB**.

### 2.5 Display Subsystem
- **Panel Technology**: 10.1-inch IPS TFT LCD with capacitive multi-touch *(distinguished from sibling `TB330FU` / Lenovo Tab M11, which uses an 11-inch 90 Hz panel)*.
- **Touch & Panel Driver Modules** *(verified in extracted `vendor_dlkm.img` & `vendor_boot.img` DTB)*:
  - Kernel touch/display modules: `hx83102e.ko` (Himax HX83102E), `jd9366ts.ko` (Jadard JD9366TS), `nt36523h.ko` (Novatek NT36523H), plus `goodix,touch` DTB node.
- **Active Resolution**: **1920 x 1200** pixels (WUXGA, 16:10 aspect ratio).
- **Interface Protocol**: Mobile Industry Processor Interface (MIPI) Display Serial Interface (DSI) 4-lane high-speed differential bus operating up to 1.0 Gbps per lane.
- **Luminance & Contrast**: 400 nits peak brightness, 1500:1 static contrast ratio.
- **Refresh Rate**: **60 Hz** standard refresh rate *(90 Hz dynamic refresh applies to sibling `TB330FU`, not `TB311FU`)*.
- **Color Gamut**: 72% NTSC / ~100% sRGB color space coverage.

### 2.6 Audio Subsystem & Speaker Configuration
- **Transducer Topology**: Dual stereo speaker configuration (`MTK_AUDIO_NUMBER_OF_SPEAKER=2`, `MTK_AUDIO_NUMBER_OF_MIC=1` verified directly in stock `vendor/etc/audio_param/AudioParamOptions.xml`; `AUDIO_CHANNEL_OUT_STEREO` verified in stock `vendor/etc/audio_policy_configuration.xml`), distinguishing TB311FU from quad-speaker sibling `TB330FU` (Lenovo Tab M11).
- **Amplification**: External Smart Power Amplifiers (`snd-soc-aw883xx.ko` with `vendor/firmware/aw883xx_acf.bin` — `MTK_AUDIO_SPEAKER_PATH=smartpa_awinic_aw883xx` — and `snd-soc-mt6660.ko` verified in `vendor_dlkm.img`) communicating via I2C and I2S/TDM digital audio links.
- **Audio Processing Architecture**: MediaTek Audio Front End (`snd-soc-mt6768-afe.ko`) coupled with MT6358 PMIC integrated audio codec (`snd-soc-mt6358.ko`) and Aurisys tuning XMLs (`vendor/etc/audio_param/`).
- **DSP Processing**: System property `ro.audio.ihaladaptervendorextension_enabled=true` (verified in `image\build.prop`) enables the vendor-specific MediaTek IHalAdapter extension.

### 2.7 Wireless Connectivity & Positioning
- **Silicon Architecture**: Integrated MediaTek MT6631 / MT6635 wireless combo silicon (`WIFI_RAM_CODE_soc1_0_1a_1.bin`, `soc1_0_ram_wifi_1a_1_hdr.bin`, `soc1_0_ram_bt_1a_1_hdr.bin`).
- **Wi-Fi Subsystem**: Dual-band IEEE 802.11 a/b/g/n/ac operating simultaneously across 2.4 GHz and 5.0 GHz spectra. Supports Wi-Fi Direct (`ro.mediatek.wlan.p2p=1`), Miracast display projection, and WPA3-Personal security.
  - Kernel Device Driver: `wlan_drv_gen4m_6768.ko` (5,627,392 bytes, verified in `vendor_dlkm.img`).
- **Bluetooth Subsystem**: Bluetooth 5.1 / 5.3 Low Energy (LE) with high-speed EDR (`bt_drv_connac1x.ko`, 101,096 bytes), supporting SBC, AAC, LDAC, and aptX audio codecs via A2DP (`vendor.mediatek.hardware.bluetooth.audio@2.2-impl.so`, `libbluetooth_audio_session_aidl_mtk.so`).
- **Global Navigation Satellite System (GNSS)**: Integrated GPS, GLONASS, Galileo, and BeiDou (BDS) receivers with A-GPS assistance (`gps_drv_stp.ko`, `android.hardware.gnss-service.mediatek`).

### 2.8 Power Management & PMIC Subsystem
- **Primary PMIC**: MediaTek MT6358 Power Management Integrated Circuit (`mediatek,mt6358` DTB nodes). Handles power sequencing, dynamic voltage and frequency scaling (DVFS, `CPU_DVFS.ko`), buck converters for CPU cores (Vproc, Vcore), LDO regulators for camera and display rails, and battery fuel gauge monitoring (`fuelgauged`).
- **Accumulator Capacity**: **5,100 mAh** lithium-ion polymer cell *(distinct from sibling `TB330FU` / Tab M11's 7,040 mAh battery)*.
- **Charging Interface**: USB 2.0 Type-C reversible port supporting up to 15W charging.

### 2.9 Camera Subsystem
- **Image Signal Processor**: MediaTek ISP 4.0T (`mediatek,mt6768-camsys` in `vendor_boot.img` DTB; `camera_isp_4_t.ko`, `camera_dpe_isp40.ko`, `camera_fdvt_isp40.ko`, `ccu_isp4.ko`, `camera_eeprom_isp4_t.ko` in `vendor_dlkm.img`).
- **Verified Sensor Matrix** *(extracted directly from `imgsensor_isp4_t.ko` symbol table)*:
  - **Rear Camera (8 MP, AF)**: GalaxyCore GC08A8 (`gc08a8_lce_mipi_raw`, `gc08a8_ofilm_mipi_raw`) and SmartSens SC820CS (`sc820cs_sunwin_mipi_raw`) multi-source sensor modules.
  - **Front Camera (5 MP, FF)**: GalaxyCore GC05A2 (`gc05a2_lce_mipi_raw`) and SmartSens SC520CS (`sc520cs_sunwin_mipi_raw`) multi-source sensor modules.
- **Camera HAL Stack**: `camerahalserver` implementing `android.hardware.camera.provider@2.6-impl-mediatek.so` and MediaTek AIDL camera services (`isphal_aidl`, `atms_aidl`, `bgservice_aidl`, `postproc_aidl`).

### 2.10 Sensor Subsystem
- **Sensor Hub Architecture**: MediaTek System Control Processor (`scp.img`, 570,656 bytes) paired with `sensorHub.ko` (114,744 bytes in `vendor_dlkm.img`), `sensors.mt6768.so`, and `android.hardware.sensors-service.multihal`.
- **Physical Sensors** *(verified in `scp.img`, `sensors.mt6768.so`, and `vendor_boot.img` DTB)*:
  - **3-Axis Accelerometer**: Multi-sourced Sensortek STK83xx (`stk83xx`), Silan SC7A20 (`sc7a20`), or STMicroelectronics LIS2DOC (`lis2doc`).
  - **Ambient Light Sensor (ALS)**: Sensortek STK3A8x (`stk3a8x`, calibrated via `als_cali.json` / `librgbwlightsensor.so`).
  - **Magnetometer / eCompass**: AKM AK09918 (`akm09918`).
  - **Hall Magnetic Sensor**: Lenovo folio cover / magnetic lid detection (`poplar,hall` node in `vendor_boot.img` DTB).
  - **Virtual / Fusion Sensors**: Gravity, Linear Acceleration, Rotation Vector, Game Rotation Vector, Device Orientation, Step Counter / Step Detector (`sensors.mt6768.so`).

---

## 3. SoC Architecture, Userspace ABI & Kernel Infrastructure

### 3.1 MediaTek Helio G85 (MT8786 / MT6768) Lineage
The MediaTek MT8786 is the tablet-specific commercial SKU of the widely deployed MT6768/MT6769 family (Helio P65, G80, G85, G88). It is fabricated on TSMC's 12nm FinFET Compact (12FFC) semiconductor process. While mobile phone variants carry the MT6769V designation, Lenovo tablets in this family use the `MT8786V` or `MT8786P1` identification.

### 3.2 Userspace ABI & 64-Bit Binder Architecture
A historical pain point across MediaTek Helio P60/P65/G80/G85 devices was the frequent use of a 32-bit userspace (`armv7a`) or a hybrid configuration enforcing a 32-bit IPC binder (`CONFIG_ANDROID_BINDER_IPC_32BIT=y`) alongside a 64-bit kernel. This forced developers to deploy special 32-bit binder Generic System Images (GSIs) or construct translation shims.

**Empirical Verification for Lenovo TB311FU**:
As proven by `image\build.prop` lines 27–30, the TB311FU uses a **Pure 64-bit Userspace** and standard **64-bit Android Binder IPC**:
```properties
ro.product.cpu.abi=arm64-v8a
ro.system.product.cpu.abilist=arm64-v8a,armeabi-v7a,armeabi
ro.system.product.cpu.abilist64=arm64-v8a
ro.system.product.cpu.abilist32=armeabi-v7a,armeabi
```
The Linux kernel is built with standard `CONFIG_ARM64=y` and **omits** `CONFIG_ANDROID_BINDER_IPC_32BIT`. As a result, standard 64-bit ARM64 GSIs (e.g., LineageOS 21, LineageOS 23.2 GSI) communicate with the hardware binder interfaces natively without translation layers.

### 3.3 Linux Kernel Release & GKI 2.0 Conformance
The stock boot image was unpacked, and the kernel payload GZIP stream was decompressed and analyzed byte-for-byte:
- **Exact Kernel Release Identification String**:
  ```text
  Linux version 6.6.82-android15-8-g076ac12bde16-ab13715361-4k (kleaf@build-host) (Android (11368308, +pgo, +bolt, +lto, +mlgo, based on r510928) clang version 18.0.0 (https://android.googlesource.com/toolchain/llvm-project 477610d4d0d988e69dbc3fae4fe86bff3f07f2b5), LLD 18.0.0) #1 SMP PREEMPT Mon Jun 30 15:06:58 UTC 2025
  ```
- **Base Kernel Version**: Linux 6.6.82 Long Term Support (LTS).
- **Kernel Architecture**: Google Generic Kernel Image (GKI 2.0), branch `android15-8`.
- **Memory Page Size**: Enforces **4 KiB page size** (`-4k` release designation; not 16K pages).
- **Toolchain**: Google Kleaf kernel build system invoking Android Clang 18.0.0 with Profile-Guided Optimization (PGO), BOLT (Binary Optimization and Layout Tool), Link-Time Optimization (LTO), and Machine Learning-Guided Optimization (MLGO).

### 3.4 Android Boot Image Header Version 4 Architecture
Android 13+ and GKI 2.0 introduce Boot Image Header Version 4 (`BOOT_HEADER_VERSION=4`), segregating kernel execution payloads from ramdisk initialization binaries across three distinct physical boot partitions:

```
+---------------------------------------------------------------------------------------+
|                               BOOT IMAGE TRINITY (V4)                                 |
+---------------------------------------------------------------------------------------+
|  boot.img (32 MiB)          |  init_boot.img (8 MiB)      |  vendor_boot.img (64 MiB) |
|  - Android Boot Header v4   |  - Android Boot Header v4   |  - VNDRBOOT Header v4     |
|  - Linux 6.6.82 Kernel GKI  |  - Generic First-Stage      |  - Vendor Ramdisk (LZ4)   |
|  - Ramdisk Size: 0 bytes    |    Ramdisk (LZ4/CPIO)       |  - DTB Blob (MT6768)      |
|  - Cmdline: '' (empty)      |  - Ramdisk Size: 3.09 MB    |  - Recovery Ramdisk (17M) |
|  - AVB 2.0 Vector Alignment |  - Generic /init & /system  |  - Cmdline: bootopt=...   |
+---------------------------------------------------------------------------------------+
```

1. **`boot.img`** (Size: exactly 33,554,432 bytes / 32.0 MiB):
   - Magic: `ANDROID!`
   - Header Version: `4` (Header size: 1,584 bytes).
   - Kernel Payload Size: `14,538,864` bytes (0xDDD870), compressed using standard GZIP (`1F 8B 08 00`).
   - Ramdisk Size: **0 bytes** (ramdisk has been completely decoupled from `boot.img`).
   - Kernel Cmdline: Empty string `''` (kernel command lines are relocated to `vendor_boot` bootconfig).
2. **`init_boot.img`** (Size: exactly 8,388,608 bytes / 8.0 MiB):
   - Magic: `ANDROID!`
   - Header Version: `4`.
   - Kernel Size: 0 bytes.
   - Ramdisk Size: `3,093,887` bytes.
   - Payload: LZ4 legacy framed archive (`02 21 4C 18`) wrapping standard POSIX CPIO archive (`070701`). Contains the generic Android first-stage init binary (`/init`), root filesystem directories, and early recovery transition logic.
3. **`vendor_boot.img`** (Size: exactly 67,108,864 bytes / 64.0 MiB):
   - Magic: `VNDRBOOT`
   - Header Version: `4`.
   - Page Size: 4,096 bytes.
   - Kernel Load Memory Address: `0x40080000`.
   - Ramdisk Load Memory Address: `0x47C80000`.
   - Device Tree Tags Load Address: `0x4BC80000`.
   - Vendor Ramdisk Total Size: `24,883,742` bytes.
   - Device Tree Blob (DTB) Size: `147,560` bytes (offset: `24,891,392`, Magic: `0xD7B7AB1E`). Contains MediaTek MT6768/MT8786 board nodes.
   - Bootconfig / Cmdline: `bootopt=64S3,32N2,64N2`.

### 3.5 Absence of Physical Recovery Partition & Embedded Recovery Placement
**CRITICAL ARCHITECTURAL FACT**:  
The Lenovo TB311FU contains **NO DEDICATED PHYSICAL `recovery` PARTITION**.  
An inspection of the 54-partition physical partition table confirms that no partition named `recovery` exists on eMMC storage.

Instead, the Android Recovery System is housed entirely inside **`vendor_boot.img`** using the Android Boot Image v4 **Vendor Ramdisk Table** mechanism. Parsing the vendor ramdisk table at byte offset `25,042,944` of `vendor_boot.img` yields two distinct entries:
- **Entry 0**:
  - Size: `7,267,481` bytes | Offset: `0`
  - Type: `1` (`VENDOR_RAMDISK_TYPE_NONE` / Default Vendor Ramdisk)
  - Content: Vendor-specific kernel modules, early platform init scripts (`init.target.rc`), and firmware load rules.
- **Entry 1**:
  - Size: `17,616,261` bytes | Offset: `7,267,481`
  - Type: `2` (`VENDOR_RAMDISK_TYPE_RECOVERY`)
  - Ramdisk Name: **`recovery`**
  - Content: Complete Android Recovery / Fastbootd environment (LZ4-compressed CPIO archive).

When the bootloader detects a recovery boot request (`misc` BCB message or key combo), Little Kernel loads Entry 1 from `vendor_boot.img` into RAM to execute recovery and fastbootd. Custom recoveries (such as TWRP) must therefore be built as a replacement `vendor_boot.img` rather than flashed to a standalone `recovery` partition.

### 3.6 Little Kernel (LK) AVB 2.0 Boot Vector Alignment Invariant
The Lenovo Little Kernel (LK) bootloader enforces strict Android Verified Boot (AVB 2.0) layout invariants for the 32 MiB `boot.img`. If an engineer flashes a custom `boot.img` generated via generic `mkbootimg` without padding to the OEM boundary, LK fails the boot verification check and forces the hardware into a **2-second Orange State reboot loop**.

The verified boot vector alignment rule discovered in downstream trees (`arthurpatrociniofernandes9-ai/kernel_lenovo_TB311FU`) and confirmed directly against stock `image\boot.img` requires:
1. **Total Image Size**: Must strictly equal **33,554,432 bytes** (32.0 MiB / `0x02000000`).
2. **VBMeta Hash Descriptor Size & Offset**:
   $$\text{VBMeta Offset} == \text{HashDescriptor.image\_size} == 14,561,280\text{ bytes } (\mathtt{0xDE3000})$$
3. **Pristine OEM VBMeta Block**: Length of 2,432 bytes located at offset `0xDE3000` (`AVB0` magic verified at `0xDE3000` in stock `boot.img`) with verification flags set to `0x00`.
4. **AVB Footer Placement**: A 64-byte AVB footer (`Magic: AVBf`) must be positioned at byte offset `33,554,368` (`0x1FFFFC0`), exactly 64 bytes before the 32 MiB boundary. Parsing stock `boot.img` at `0x1FFFFC0` (big-endian `AvbFooter`) confirms: `version = 1.0`, `original_image_size = 14,561,280` bytes, `vbmeta_offset = 0xDE3000`, `vbmeta_size = 2,432` bytes.

```
0x00000000 +---------------------------------------------------------------+
           | Android Boot Image Header v4 (4,096 bytes)                    |
0x00001000 +---------------------------------------------------------------+
           | GKI 6.6 Kernel Payload (Image.gz / Image)                     |
           | Zero Padding filling space up to offset 0xDE3000              |
0x00DE3000 +---------------------------------------------------------------+
           | OEM VBMeta Block (2,432 bytes, flags=0x00)                    |
           | Zero Padding filling space up to offset 0x1FFFFC0             |
0x01FFFFC0 +---------------------------------------------------------------+
           | AVB Footer (64 bytes, Magic: 'AVBf')                          |
0x02000000 +---------------------------------------------------------------+ (33,554,432 Bytes)
```

---

## 4. Complete 54-Partition Physical Storage Layout

The physical eMMC storage on the Lenovo TB311FU is mapped via a GUID Partition Table (GPT) into **54 distinct physical partitions** (Index 0 through 53). This complete, verbatim layout was extracted directly from the factory SP Flash Tool scatter specification (`MT6768_Android_scatter.txt`) and verified through live BROM DLL diagnostic traces (`BROM_DLL_V5.log`).

### 4.1 Master 54-Partition Physical Map

*Note: `GPT Size (Bytes)` and `GPT Size (Hex)` report true physical GPT partition container allocations (`next_start - start` on `EMMC_USER`, verified from `BROM_DLL_V5.log`), while mapped payload file sizes (which may be smaller than the partition container) are shown in parentheses.*

| Index | Partition Name | Linear Start Addr | GPT Size (Bytes) | GPT Size (Hex) | Mapped Firmware File (Image Size) | Flashing Rules & Safety Directives |
| :---: | :--- | :--- | :--- | :--- | :--- | :--- |
| **0** | `preloader` | `0x0000000000000000` | 330,648 | `0x00050B98` | `preloader_tb8786p1_64_k66.bin` (330,648 B; 4 MiB `EMMC_BOOT_1`) | Boot Partition 1. Low-level initialization. |
| **1** | `pgpt` | `0x0000000000000000` | 32,768 | `0x00008000` | *None* | Primary GPT header and partition table. |
| **2** | `misc` | `0x0000000000008000` | 524,288 | `0x00080000` | *None* | Bootloader Control Block (BCB) commands. |
| **3** | `para` | `0x0000000000088000` | 524,288 | `0x00080000` | *None* | MediaTek runtime parameters. |
| **4** | `lenovocust` | `0x0000000000108000` | 314,572,800 | `0x12C00000` | `lenovocust.img` (70,040 B) | Lenovo region/carrier customizations. |
| **5** | `lenovoraw` | `0x0000000012D08000` | 16,777,216 | `0x01000000` | `lenovoraw.img` (16,777,216 B) | Lenovo factory calibration raw store. |
| **6** | `lenovolock` | `0x0000000013D08000` | 524,288 | `0x00080000` | *None* | Lenovo hardware locking flags. |
| **7** | `lenovosku_1` | `0x0000000013D88000` | 524,288 | `0x00080000` | *None* | Hardware SKU variation block 1. |
| **8** | `lenovosku_2` | `0x0000000013E08000` | 524,288 | `0x00080000` | *None* | Hardware SKU variation block 2. |
| **9** | `expdb` | `0x0000000013E88000` | 20,971,520 | `0x01400000` | *None* | Exception database crash log dump. |
| **10** | `frp` | `0x0000000015288000` | 1,048,576 | `0x00100000` | *None* | Factory Reset Protection token area. |
| **11** | `vbmeta_a` | `0x0000000015388000` | 8,388,608 | `0x00800000` | `vbmeta.img` (12,288 B) | Android Verified Boot root metadata (Slot A). |
| **12** | `vbmeta_system_a` | `0x0000000015B88000` | 8,388,608 | `0x00800000` | `vbmeta_system.img` (4,096 B) | AVB chain descriptor for system (Slot A). |
| **13** | `vbmeta_vendor_a` | `0x0000000016388000` | 8,388,608 | `0x00800000` | `vbmeta_vendor.img` (4,096 B) | AVB chain descriptor for vendor (Slot A). |
| **14** | `vbmeta_b` | `0x0000000016B88000` | 8,388,608 | `0x00800000` | *None* | Android Verified Boot root metadata (Slot B). |
| **15** | `vbmeta_system_b` | `0x0000000017388000` | 8,388,608 | `0x00800000` | *None* | AVB chain descriptor for system (Slot B). |
| **16** | `vbmeta_vendor_b` | `0x0000000017B88000` | 8,388,608 | `0x00800000` | *None* | AVB chain descriptor for vendor (Slot B). |
| **17** | `md_udc` | `0x0000000018388000` | 23,699,456 | `0x0169A000` | *None* | Modem user data configuration cache. |
| **18** | `metadata` | `0x0000000019A22000` | 33,554,432 | `0x02000000` | *None* | FBE encryption metadata / dynamic LP headers. |
| **19** | `nvcfg` | `0x000000001BA22000` | 33,554,432 | `0x02000000` | *None* | **PROTECTED**. Non-volatile config data. |
| **20** | `nvdata` | `0x000000001DA22000` | 67,108,864 | `0x04000000` | *None* | **CRITICAL PROTECTED**. Ext4 device calibration. |
| **21** | `persist` | `0x0000000021A22000` | 50,331,648 | `0x03000000` | *None* | Persistent sensor calibration data. |
| **22** | `protect1` | `0x0000000024A22000` | 8,388,608 | `0x00800000` | *None* | **CRITICAL PROTECTED**. Radio & SIM data. |
| **23** | `protect2` | `0x0000000025222000` | 14,540,800 | `0x00DDE000` | *None* | **CRITICAL PROTECTED**. Radio & IMEI data. |
| **24** | `seccfg` | `0x0000000026000000` | 8,388,608 | `0x00800000` | *None* | **SECURITY BITMAP**. Bootloader unlock flag. |
| **25** | `md1img_a` | `0x0000000026800000` | 134,217,728 | `0x08000000` | `md1img.img` (4,288 B) | Modem firmware binary (Slot A). |
| **26** | `spmfw_a` | `0x000000002E800000` | 1,048,576 | `0x00100000` | `spmfw.img` (49,360 B) | System Power Management firmware (Slot A). |
| **27** | `scp_a` | `0x000000002E900000` | 6,291,456 | `0x00600000` | `scp.img` (570,656 B) | System Control Processor firmware (Slot A). |
| **28** | `sspm_a` | `0x000000002EF00000` | 1,048,576 | `0x00100000` | `sspm.img` (503,184 B) | Secure System Power Manager (Slot A). |
| **29** | `gz_a` | `0x000000002F000000` | 16,777,216 | `0x01000000` | `gz.img` (3,063,120 B) | GenieZone microkernel / hypervisor (Slot A). |
| **30** | `lk_a` | `0x0000000030000000` | 2,097,152 | `0x00200000` | `lk.img` (1,296,256 B) | Little Kernel bootloader (Slot A). |
| **31** | `boot_a` | `0x0000000030200000` | 33,554,432 | `0x02000000` | `boot.img` (33,554,432 B) | Linux 6.6 GKI Kernel Image (Slot A). |
| **32** | `vendor_boot_a` | `0x0000000032200000` | 67,108,864 | `0x04000000` | `vendor_boot.img` (67,108,864 B) | Vendor ramdisk, DTB, & Recovery (Slot A). |
| **33** | `init_boot_a` | `0x0000000036200000` | 8,388,608 | `0x00800000` | `init_boot.img` (8,388,608 B) | Generic First-Stage Ramdisk (Slot A). |
| **34** | `dtbo_a` | `0x0000000036A00000` | 8,388,608 | `0x00800000` | `dtbo.img` (8,388,608 B) | Device Tree Blob Overlay (Slot A). |
| **35** | `tee_a` | `0x0000000037200000` | 6,291,456 | `0x00600000` | `tee.img` (2,157,408 B) | Trusted Execution Environment OS (Slot A). |
| **36** | `sec1` | `0x0000000037800000` | 2,097,152 | `0x00200000` | *None* | MediaTek security region 1. |
| **37** | `proinfo` | `0x0000000037A00000` | 3,145,728 | `0x00300000` | *None* | **PROTECTED**. Serial numbers and barcode info. |
| **38** | `boot_para` | `0x0000000037D00000` | 27,262,976 | `0x01A00000` | *None* | Boot parameters and LK arguments. |
| **39** | `nvram` | `0x0000000039700000` | 67,108,864 | `0x04000000` | *None* | **CRITICAL PROTECTED**. Factory MACs/RF tables. |
| **40** | `logo` | `0x000000003D700000` | 9,437,184 | `0x00900000` | `logo.bin` (3,873,792 B) | Boot splash screen bitmap array. |
| **41** | `md1img_b` | `0x000000003E000000` | 134,217,728 | `0x08000000` | *None* | Modem firmware binary (Slot B). |
| **42** | `spmfw_b` | `0x0000000046000000` | 1,048,576 | `0x00100000` | *None* | System Power Management firmware (Slot B). |
| **43** | `scp_b` | `0x0000000046100000` | 6,291,456 | `0x00600000` | *None* | System Control Processor firmware (Slot B). |
| **44** | `sspm_b` | `0x0000000046700000` | 1,048,576 | `0x00100000` | *None* | Secure System Power Manager (Slot B). |
| **45** | `gz_b` | `0x0000000046800000` | 16,777,216 | `0x01000000` | *None* | GenieZone microkernel (Slot B). |
| **46** | `lk_b` | `0x0000000047800000` | 2,097,152 | `0x00200000` | *None* | Little Kernel bootloader (Slot B). |
| **47** | `boot_b` | `0x0000000047A00000` | 33,554,432 | `0x02000000` | *None* | Linux 6.6 GKI Kernel Image (Slot B). |
| **48** | `vendor_boot_b` | `0x0000000049A00000` | 67,108,864 | `0x04000000` | *None* | Vendor ramdisk, DTB, & Recovery (Slot B). |
| **49** | `init_boot_b` | `0x000000004DA00000` | 8,388,608 | `0x00800000` | *None* | Generic First-Stage Ramdisk (Slot B). |
| **50** | `dtbo_b` | `0x000000004E200000` | 8,388,608 | `0x00800000` | *None* | Device Tree Blob Overlay (Slot B). |
| **51** | `tee_b` | `0x000000004EA00000` | 6,291,456 | `0x00600000` | *None* | Trusted Execution Environment OS (Slot B). |
| **52** | `super` | `0x000000004F000000` | 11,811,160,064 | `0x2C0000000` | `super.img` (7,101,656,360 B sparse) | Dynamic logical container (11.00 GiB raw). |
| **53** | `userdata` | `0x000000030F000000` | Remaining eMMC | - | `userdata.img` (90,436 B sparse) | Ext4/F2FS user storage & application data. |

### 4.2 Non-Volatile Calibration & Safety Protection Directives
The following partitions store factory calibration, unique serializations, cryptographic certificates, and radio matrix calibrations:
- **`nvram` (Partition 39)**: Stores raw binary NVRAM databases including hardware Wi-Fi and Bluetooth MAC addresses, RF calibration tables, and baseband tuning parameters.
- **`nvdata` (Partition 20)**: Ext4 filesystem housing runtime-modified NVRAM records.
- **`protect1` (Partition 22) & `protect2` (Partition 23)**: MediaTek protected areas storing SIM, RF calibration, and IMEI authentication structures.
- **`proinfo` (Partition 37)**: Contains the factory electronic serial number, PCB barcode, and Lenovo hardware SKU information.
- **`seccfg` (Partition 24)**: Houses the hardware security configuration bitfield controlling whether the bootloader is locked or unlocked.

**MANDATORY SAFETY RULE**:  
**NEVER execute `fastboot erase` or flash blank data to `nvram`, `nvdata`, `protect1`, `protect2`, or `proinfo`.** Erasing these blocks wipes the RF calibration matrix, permanently destroys Wi-Fi/Bluetooth hardware MAC addresses, and permanently invalidates Widevine L1 cryptographic keys with zero possibility of remote regeneration.

---

## 5. Dynamic Super Partition Architecture & File Layout

The Lenovo TB311FU implements the Android Dynamic Partitions specification (`liblp`). Instead of fixed physical eMMC partitions for operating system binaries, all system payloads reside as **logical partitions** stacked inside the single physical container partition **`super`** (Partition 52).

### 5.1 Dynamic Super Geometry & Constraints
Extracted directly by binary parsing of `image\super_empty.img` (`LP_METADATA_GEOMETRY_MAGIC = 0x616c4467`, `LP_METADATA_HEADER_MAGIC = 0x414c5030`):

| Parameter | Exact Value | Human-Readable Size | Description |
| :--- | :--- | :--- | :--- |
| **Super Block Device Size** | `11,811,160,064` bytes | **11,264.0 MiB (11.00 GiB)** | Total physical allocation of `super` partition on eMMC |
| **First Logical Sector** | `2048` | `1,048,576` bytes (1.0 MiB) | Physical start offset of logical partition data |
| **Sector Alignment** | `1,048,576` bytes | **1.0 MiB** | Logical sector alignment boundary |
| **Metadata Region Size** | `65,536` bytes | **64 KiB** | Dedicated metadata header table size |
| **Metadata Slot Count** | `3` | 3 Slots (`slot 0`, `slot 1`, `slot 2`) | Redundant `liblp` metadata slots parsed from `super_empty.img` |
| **Dynamic Partition Group** | `main_a` & `main_b` | - | Target update groups |
| **Group Size Ceiling** | `11,809,062,912` bytes | **~10.998 GiB** | Maximum permissible combined sum of all logical images |
| **Default Group Size** | `0` bytes | 0 MiB | Unused default group ceiling |

### 5.2 Dynamic Logical Partitions (Virtual A/B)
The 11.00 GiB dynamic `super` partition contains **14 logical partitions** across the dual Virtual A/B slots (`_a` and `_b`):
1. **`system_a` / `system_b`**: Core Android Open Source Project operating system runtime and frameworks.
2. **`vendor_a` / `vendor_b`**: MediaTek BSP HAL binaries, hardware services, and proprietary libraries.
3. **`product_a` / `product_b`**: Lenovo apps, device overlays, and system font assets.
4. **`system_ext_a` / `system_ext_b`**: MediaTek and Lenovo system extension services.
5. **`vendor_dlkm_a` / `vendor_dlkm_b`**: Vendor Dynamic Loadable Kernel Modules.
6. **`system_dlkm_a` / `system_dlkm_b`**: System Dynamic Loadable Kernel Modules.
7. **`odm_dlkm_a` / `odm_dlkm_b`**: Original Design Manufacturer Dynamic Loadable Kernel Modules.

### 5.3 Filesystem Architecture: EROFS
All dynamic logical partitions inside `super.img` are formatted using **EROFS** (Enhanced Read-Only File System).  
- **Magic Constant**: `EROFS_SUPER_MAGIC_V1 = 0xE0F5E1E2`.
- **Validation**: Verified directly at byte offset `1024` across `vendor_dlkm.img`, `system_dlkm.img`, and `odm_dlkm.img`.
- **Characteristics**: EROFS provides high-performance compression (LZ4 / MicroLZMA) and direct memory paging, outperforming legacy squashfs and read-only ext4 filesystems in random-read latency and memory overhead.

### 5.4 ROM File Map Inventory
The factory stock package provides comprehensive filesystem mapping manifests tracking the exact file counts inside each dynamic image:
- **`system.map`**: 2,596 files (Core Android framework, fonts, media, and bin tools).
- **`vendor.map`**: 1,632 files (MediaTek camera, audio, display, and radio HALs).
- **`product.map`**: 374 files (Lenovo product overlays and bundled assets).
- **`system_ext.map`**: 563 files (Carrier and extended telephony services).
- **`vendor_dlkm.map`**: 178 files (Kernel `.ko` module binaries for MediaTek peripheral drivers).
- **`system_dlkm.map`**: 81 files (Core GKI kernel modules).
- **`odm_dlkm.map`**: 1 file (OEM-specific module load rule).

### 5.5 Partition Stacking Rules for Custom ROMs
When compiling custom ROMs (LineageOS / ArrowOS) and repacking `super.img` using the AOSP tool `lpmake`:
1. **Ceiling Compliance**: The total cumulative byte sum of `system_a + vendor_a + product_a + system_ext_a + vendor_dlkm_a + system_dlkm_a + odm_dlkm_a` must **strictly stay below 11,809,062,912 bytes**.
2. **Prohibited Partitions in `super`**:
   - **`odm`**: Must NOT be declared as a separate logical partition unless populated; TB311FU routes ODM logic through `vendor` and `odm_dlkm`.
   - **`init_boot`**: Must NEVER be placed inside `super.img`. `init_boot` is a static physical eMMC partition (Partition 33/49) loaded by LK before dynamic partitions are mounted.

---

## 6. Bootloader Architecture & Cryptographic Unlocking Procedures

Lenovo MediaTek tablets implement strict Little Kernel (LK) bootloader security. Unlike standard Google Pixel or Motorola devices, issuing a bare `fastboot flashing unlock` or `fastboot oem unlock` without an authorization token is strictly rejected by the bootloader:
```text
FAILED (remote: 'unknown command' or 'Not allowed')
```
Unlocking requires either authenticating with an LK cryptographic serial unlock token (`sn.img`) or utilizing a low-level BootROM (BROM) memory exploit.

```
+---------------------------------------------------------------------------------------+
|                             BOOTLOADER UNLOCKING WORKFLOW                             |
+---------------------------------------------------------------------------------------+
| Method A: LK Fastboot Token Unlock             | Method B: BROM Hardware Exploit      |
| 1. Query Hardware Serial Hashes:               | 1. Power off tablet completely.      |
|    fastboot getvar Bootloader_SN_Part1         | 2. Hold [Vol+] + [Vol-] and plug USB.|
|    fastboot getvar Bootloader_SN_Part2         | 3. Handshake BROM (VID 0E8D PID 0003)|
| 2. Generate 356-byte 'sn.img' token:           | 4. Exploit SLA/DAA via mtkclient:    |
|    - 20B magic + 20B binary flags (40B)        |    python mtk da seccfg unlock       |
|    - 64 bytes ASCII serial (sn1 + sn2)         | 5. Directly sets unlock bit in       |
|    - 252 null bytes padding                    |    'seccfg' partition.               |
| 3. Flash token: fastboot flash unlock sn.img   | 6. Take full disaster recovery       |
| 4. Execute: fastboot oem unlock                |    partition backups.                |
| 5. Confirm on screen with Volume Up.           |                                      |
+------------------------------------------------+--------------------------------------+
```

### 6.1 Method A: LK Fastboot Token Unlock (Standard Developer Method)

#### Step 1: Enable Operating System Developer Hooks
1. Power on the tablet and boot into the stock ZUI / Android OS.
2. Navigate to **Settings -> About Tablet** and tap **Build Number** 7 consecutive times to activate Developer Options.
3. Open **Settings -> System -> Developer Options**:
   - Enable **OEM Unlocking** (`sys.oem_unlock_allowed=1`).
   - Enable **USB Debugging** (`persist.sys.usb.config=adb`).
4. Connect the tablet to the host workstation via USB and authorize the workstation's ADB RSA key fingerprint.

#### Step 2: Query Hardware Serial Hashes in LK Fastboot
Reboot the device from an authorized ADB shell into the Little Kernel bootloader:
```bash
adb reboot bootloader
```
Once the device displays the fastboot banner, execute the fastboot variable queries to retrieve the two 32-character hexadecimal serial hash strings:
```bash
fastboot getvar Bootloader_SN_Part1
fastboot getvar Bootloader_SN_Part2
```
*Example Fastboot Output*:
```text
Bootloader_SN_Part1: a1b2c3d4e5f60718293a4b5c6d7e8f90
Bootloader_SN_Part2: 1234567890abcdef1234567890abcdef
Finished. Total time: 0.005s
```

#### Step 3: Assemble the Exact 356-Byte `sn.img` Token Binary
Binary inspection of stock `lk.img` (offset `0xa2050`: `bl_sn = %s\n bl_sn_2 = %s \n`, `1a2blenovo3c4d5e\x00\x00\x00\x00`, `Invalid unlock image header`, `image header pass!`) and the verified workspace sample `sn.img` confirms the Little Kernel bootloader validates a proprietary **356-byte** container structured as follows:
- **Offset `0x000` to `0x013` (20 Bytes)**: Fixed Little Kernel Magic Header:  
  `31 61 32 62 6c 65 6e 6f 76 6f 33 63 34 64 35 65 00 00 00 00` (`b"1a2blenovo3c4d5e\x00\x00\x00\x00"`).
- **Offset `0x014` to `0x027` (20 Bytes)**: Binary Control Flag Block:  
  `00 00 00 00 01 00 00 00 00 00 00 00 00 00 00 00 01 00 00 00` (`b"\x00\x00\x00\x00\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x01\x00\x00\x00"`).
- **Offset `0x028` to `0x067` (64 Bytes)**: Direct lowercase ASCII concatenation of `Bootloader_SN_Part1` (32 hex chars) and `Bootloader_SN_Part2` (32 hex chars), zero spaces.
- **Offset `0x068` to `0x163` (252 Bytes)**: Binary null padding (`b"\x00" * 252`).
- **Total Binary Size**: Strictly **356 bytes** (`20 + 20 + 64 + 252 = 356`).

> For the full production CLI utility with fastboot auto-detection and interactive prompts, use `generate_sn_token.py` and follow `BOOTLOADER_UNLOCK_GUIDE.md` in the workspace root.

#### Verified Python Token Generator Script (`generate_sn_token.py`)
```python
#!/usr/bin/env python3
"""
Lenovo TB311FU Bootloader Token Generator
Synthesizes the exact 356-byte sn.img unlock token for Little Kernel (LK).
"""
import sys

def build_unlock_token(sn1: str, sn2: str, output_path: str = "sn.img") -> None:
    sn1_clean = sn1.strip().lower()
    sn2_clean = sn2.strip().lower()
    concatenated_sn = (sn1_clean + sn2_clean).encode("ascii")

    if len(concatenated_sn) != 64:
        raise ValueError(f"Error: Combined serial must be exactly 64 bytes! Got {len(concatenated_sn)} bytes.")

    magic_header = b"1a2blenovo3c4d5e\x00\x00\x00\x00"  # 20 bytes (0x000-0x013)
    binary_flag = (
        b"\x00\x00\x00\x00\x01\x00\x00\x00"
        b"\x00\x00\x00\x00\x00\x00\x00\x00"
        b"\x01\x00\x00\x00"
    )  # 20 bytes (0x014-0x027)
    null_padding = b"\x00" * 252  # 252 bytes (0x068-0x163)

    token_bytes = magic_header + binary_flag + concatenated_sn + null_padding
    assert len(token_bytes) == 356, f"Token size mismatch: {len(token_bytes)}"

    with open(output_path, "wb") as f:
        f.write(token_bytes)
    print(f"[+] Successfully generated 356-byte unlock token at: {output_path}")

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python generate_sn_token.py <Bootloader_SN_Part1> <Bootloader_SN_Part2>")
        sys.exit(1)
    build_unlock_token(sys.argv[1], sys.argv[2])
```

#### Step 4: Flash Token and Confirm Unlock
1. Flash the generated 356-byte token to the bootloader's unlock partition:
   ```bash
   fastboot flash unlock sn.img
   ```
2. Trigger the OEM unlock procedure (verified command strings in `lk.img` at `0x9ff80`–`0xa0108`: `oem unlock`, `oem unlock-flash`, `oem lock-flash`, `flashing lock`, `Bootloader_SN_Part1`, `Bootloader_SN_Part2`):
   ```bash
   fastboot oem unlock
   ```
3. Look at the tablet screen. The Little Kernel bootloader will display a confirmation warning (verified verbatim in `lk.img` at `0xa1900`–`0xa1b00`):
   ```text
   Unlock bootloader?
   If you unlock the bootloader, you will be able to install custom operating system software on this phone.
   Press the Volume UP/Down buttons to select Yes or No.
   Yes (Volume UP ): Unlock(may void warranty).
   No  (Auto exit after 5 seconds): Do not unlock bootloader.
   ```
4. Press the physical **Volume Up** button on the tablet chassis.
5. The device immediately formats `/data` and `/metadata` (Factory Reset) and reboots with an unlocked bootloader (`SEC_CFG` updated in Partition 24 `seccfg`):
   - `ro.boot.flash.locked=0`
   - `ro.boot.verifiedbootstate=orange` (verified in `lk.img` at `0xaf85c`: `Orange State: Your device has been unlocked and can't be trusted`)

---

### 6.2 Method B: Hardware BROM Exploit via `mtkclient` (Disaster Recovery & Direct Unlock)
If the tablet is soft-bricked, boot-looping, or unable to reach fastboot, the MediaTek BootROM (BROM) memory exploit can bypass authentication and unlock the security flags directly on the eMMC chip.

#### Step 1: Establish BootROM Handshake
1. Completely power down the tablet (hold Power for 15 seconds).
2. Press and hold both physical volume buttons simultaneously: **[Volume Up] + [Volume Down]**.
3. While holding both buttons, insert the USB-C cable connected to the workstation.
4. The device connects to the host in BROM mode, enumerating as:
   - USB Hardware IDs: `VID: 0x0E8D`, `PID: 0x0003` (MediaTek USB Port).

#### Step 2: Exploit SLA / DAA and Unlock `seccfg`
Using `mtkclient` (which leverages the MediaTek BootROM USB control transfer memory corruption vulnerability):
```bash
python mtk da seccfg unlock
```
This tool bypasses Serial Link Authentication (SLA) and Download Agent Authentication (DAA), executes a payload in SRAM, and writes the unlocked security bitmask directly to the physical `seccfg` partition (Partition 24).

#### Step 3: Mandatory Disaster Recovery Calibration Backup Commands
Before executing any further write operations, take full binary backups of all device-unique partitions:
```bash
# Backup unique RF calibration, MAC addresses, and security keys
python mtk r nvram,nvdata,protect1,protect2,proinfo,seccfg,persist backup_security/

# Backup boot and AVB partitions
python mtk r boot_a,boot_b,vendor_boot_a,vendor_boot_b,init_boot_a,init_boot_b,vbmeta_a,vbmeta_b backup_boot/
```

---

### 6.3 Widevine L1 to L3 Fallback Warning
**PERMANENT DRM IMPLICATION**:  
Unlocking the bootloader on Lenovo MediaTek devices blows a permanent hardware security state in the TrustZone TEE. As an immediate consequence:
- The Widevine DRM level permanently downgrades from **Widevine L1** (HD / 1080p / 4K Netflix, Disney+, Amazon Prime Video) to **Widevine L3** (standard definition 480p streaming only).
- Relocking the bootloader via `fastboot oem lock` does **not** restore Widevine L1 on Lenovo MT8786 tablets once custom images or unlocked boot states have been registered by the RPMB security block.

---

## 7. Factory Flashing Protocols & Tooling Architecture

Flashing the Lenovo TB311FU requires understanding the three distinct operational execution levels: **BROM / Preloader Mode**, **Bootloader Fastboot (LK)**, and **Recovery Fastboot (Fastbootd)**.

```
+---------------------------------------------------------------------------------------+
|                                FLASHING DOMAIN MATRIX                                 |
+---------------------------------------------------------------------------------------+
| 1. SP Flash Tool / RSA (BROM/Preloader)                                               |
|    - Targets: Entire eMMC, GPT, Preloader, NVRAM, LK, and Raw Partition Tables         |
|    - Requires: MT6768_Android_scatter.txt, MTK_AllInOne_DA.bin, auth_sv5.auth        |
|    - Mode: Device powered off, USB plugged with BROM key combination                  |
+---------------------------------------------------------------------------------------+
| 2. Bootloader Fastboot (Little Kernel)                                                |
|    - Targets: STATIC physical partitions ONLY                                         |
|    - Valid: boot, vendor_boot, init_boot, dtbo, vbmeta, lk                            |
|    - Invalid: system, vendor, product (returns 'remote: partition doesn't exist')     |
|    - Invocation: adb reboot bootloader                                                |
+---------------------------------------------------------------------------------------+
| 3. Userspace Fastbootd (Embedded in vendor_boot Recovery)                             |
|    - Targets: DYNAMIC logical partitions ONLY                                         |
|    - Valid: system, vendor, product, system_ext, vendor_dlkm, system_dlkm             |
|    - Invocation: fastboot reboot fastboot                                             |
+---------------------------------------------------------------------------------------+
```

### 7.1 Official Factory Rescue: Lenovo RSA & SP Flash Tool
The official flashing utility packaged by Lenovo Rescue and Smart Assistant (RSA) is **MediaTek SP Flash Tool v5.2404.00**:
- **Tool Distribution Path**: `C:\ProgramData\RSA\Download\ToolFiles\SP_Flash_Tool_V5.24_TB311.zip`
- **Main Binary**: `flash_tool.exe` (v5.2404.00, 10,579,456 bytes)
- **Scatter Configuration**: `MT6768_Android_scatter.txt`
- **Authentication Key**: `auth_sv5.auth` (Lenovo RSA cloud-negotiated RSA-2048 authentication key)
- **Factory Execution Command**:
  ```cmd
  flash_tool.exe -i flash.xml -s %~dp0image\MT6768_Android_scatter.txt
  ```
SP Flash Tool programs partitions at the physical eMMC block layer, restoring a completely bricked device to pristine factory software.

> **Bootloader Relocking Warning**: The factory `flash.xml` executes `<scene>FIRMWARE_UPGRADE</scene>` with `auto-format="true" auto-format-flag="FormatAll"`, which formats `seccfg` (Partition 24) and triggers `lk.img` (`Initializing seccfg major NV`) to reset the bootloader to **LOCKED**. See [`BRICK_RECOVERY_AND_RELOCKING.md`](BRICK_RECOVERY_AND_RELOCKING.md) for full relocking analysis and safe `Download Only` / Fastboot / `mtkclient` recovery procedures.

### 7.2 Bootloader Fastboot (LK) vs. Recovery Fastbootd Workflow

#### Phase 1: Static Partition Flashing in Bootloader Fastboot
When flashing custom kernels, ramdisks, or device tree blobs, boot the device into LK Fastboot:
```bash
adb reboot bootloader
```
Verify connectivity:
```bash
fastboot devices
```
Flash the static partitions (explicitly targeting the active slot, typically `_a`):
```bash
# Flash Linux 6.6 GKI Kernel Image
fastboot flash boot_a boot.img

# Flash Generic First-Stage Ramdisk
fastboot flash init_boot_a init_boot.img

# Flash Vendor Ramdisk, DTB, and Recovery
fastboot flash vendor_boot_a vendor_boot.img

# Flash Device Tree Blob Overlay
fastboot flash dtbo_a dtbo.img

# Flash Android Verified Boot Metadata (disabling verity)
fastboot --disable-verity --disable-verification flash vbmeta_a vbmeta.img
```

#### Phase 2: Dynamic Partition Flashing in Fastbootd
**COMMON PITFALL**:  
Attempting to execute `fastboot flash system_a system.img` in Bootloader Fastboot **will fail immediately**:
```text
FAILED (remote: 'This partition doesn't exist')
```
This is because Little Kernel does not parse dynamic `liblp` metadata; it only knows about physical GPT partitions. To flash logical partitions, transition into **Fastbootd**:
```bash
fastboot reboot fastboot
```
The tablet will reboot into the userspace recovery ramdisk, launching the fastboot daemon (`fastbootd`). The screen will display **"fastbootd"** with a graphical menu. Now, execute logical partition flashing:
```bash
# Flash Logical Operating System Partitions
fastboot flash system_a system.img
fastboot flash system_ext_a system_ext.img
fastboot flash product_a product.img
fastboot flash vendor_a vendor.img

# Wipe Userdata and Factory Reset
fastboot erase userdata
# Or format userdata:
fastboot -w

# Reboot into the newly flashed system
fastboot reboot
```

*Note on `fastboot -w` failure*: If `fastboot -w` reports `FAILED (remote: 'File system type raw not supported')`, select the "Wipe data / Factory reset" option directly from the recovery on-screen menu using the physical hardware buttons.

---

## 8. Sibling Ecosystem, Reference Repositories & Platform Quirks

### 8.1 Sibling & Similar Devices Cross-Reference

| Device Marketing Name | Codename | SoC Model | Architecture & Kernel | Sibling Value & Usability for TB311FU |
| :--- | :--- | :--- | :--- | :--- |
| **Lenovo Tab** (`TB311FU`) | `poplar` | MT8786 (Helio G85) | arm64-v8a / Linux 6.6 LTS GKI 2.0 / Boot v4 / Virtual A/B | **Direct Target Device (`TB311FU`)**. 10.1" 60 Hz, 5,100 mAh, dual stereo speakers (`MTK_AUDIO_NUMBER_OF_SPEAKER=2`). |
| **Lenovo Tab M11** | `barley` (`TB330FU`) | MT6769H (Helio G88) | arm64-v8a / Linux 5.10/6.6 / Boot v4 / Virtual A/B | **Related MediaTek Tablet Sibling**. 11" 90 Hz display, 7,040 mAh battery, quad speakers (hardware differs from TB311FU). |
| **Lenovo Tab M9 (Base Model)** | `tc422` (`TB310FU`) | MT6769V (Helio G80) | arm64-v8a / Linux 4.19/5.10 / Virtual A/B | **Predecessor Tablet Sibling**. Shares Lenovo base project tree `tc422` and fastboot token unlock syntax. |
| **Lenovo Tab M10 Plus 3rd Gen** | `TB125FU` | MT6769V/CB (Helio G80) | arm64-v8a / Linux 4.14/5.10 / Dynamic Partitions | **MediaTek Tablet Architecture Sibling**. *(Note: TB128FU is Qualcomm Snapdragon 680 / SM6225; TB125FU is MTK).* |
| **Lenovo Tab M10 FHD Plus 2nd Gen** | `achilles6` (`TB-X606F`) | MT6762 (Helio P22T) | arm64-v8a / Linux 4.9 | **Lenovo Tablet Reference**. Reference for LK unlock token header patterns and Lenovo tablet audio policy structure. |
| **Xiaomi Redmi 9 / 9 Prime** | `lancelot` / `galahad`| MT6769V/CU (Helio G80) | arm64-v8a / Linux 4.14 / LineageOS 20 & 21 Official | **Gold Standard Open-Source MediaTek Tree**. Reference implementation for LineageOS MTK HALs and sepolicy. |
| **Realme 6i / Narzo 10** | `RMX2040` | MT6769V (Helio G80) | arm64-v8a / Linux 4.14 / Custom ROMs | Mobile phone MT6768 reference for power management and radio interfaces. |

### 8.2 Discovered Public Repositories & Open-Source Trees

1. **`arthurpatrociniofernandes9-ai/kernel_lenovo_TB311FU`** (Maintained by Azmathulla Shaik / @BangerSoul):
   - **Repository Scope**: Downstream Linux 6.6 LTS PoplarKernel source tree for TB311FU.
   - **Key Assets**:
     - `arch/arm64/configs/tb311fu_defconfig` (212,232 bytes): Complete downstream kernel defconfig.
     - `arch/arm64/configs/halium_tb311fu_defconfig` (212,056 bytes): Ubuntu Touch / Halium defconfig.
     - `tools/assemble_boot_vector.py`: Production Python tool ensuring the 32 MiB AVB 2.0 boot vector invariant (`VBMeta Offset == 14,561,280 bytes`).
     - Backlight floor clamp patch preventing 0-nit display blackout.
2. **`arthurpatrociniofernandes9-ai/ArrowOS_TB311FU`** (Maintained by Azmathulla Shaik / @BangerSoul):
   - **Repository Scope**: ArrowOS 14 (Android 14) custom ROM build and partition stacking pipeline.
   - **Key Assets**:
     - `tools/build_super.sh`: Production bash tool constructing sparse dynamic `super.img` with exact 11.00 GiB geometry.
     - Target partition definitions: `system_a`, `vendor_a`, `product_a`, `system_ext_a`.
3. **`soumarcelino/lenovo-tb311fu-twrp-vendor_boot`**:
   - **Repository Scope**: Team Win Recovery Project (TWRP) recovery tree targeting TB311FU.
   - **Key Assets**: Custom `vendor_boot.img` embedding TWRP ramdisk as Vendor Ramdisk Table Entry 1.
4. **`soumarcelino/linux-lenovo-tb311fu`**:
   - **Repository Scope**: Pure Arch Linux ARM and Plasma Mobile distribution for Lenovo TB311FU.
   - **Verified Functionality**: Hardware-accelerated Mali-G52 GPU via Panfrost open-source DRM driver, touchscreen, battery fuel gauge, and Wi-Fi.
5. **`soumarcelino/lenovo-tb311fu-wifi-fix-magisk`**:
   - **Repository Scope**: Magisk fix addressing out-of-tree GKI Wi-Fi loading dependencies (`rfkill.ko` and `libarc4.ko`).
6. **`hayro85/tb311fu-lineageos-installer`**:
   - **Repository Scope**: Automated GUI installer for flashing LineageOS on TB311FU.
   - **Empirical Milestone**: Successfully deployed **LineageOS 23.2 (Android 16 GSI)** on TB311FU on 2026-11-11 with verified working Wi-Fi, camera, audio, touch, and UI hardware acceleration.
7. **`LineageOS/android_device_xiaomi_lancelot` & `android_device_xiaomi_mt6768-common`**:
   - **Repository Scope**: Official LineageOS trees for MT6768 platform.
   - **Key Assets**: MediaTek AIDL/HIDL audio, Bluetooth, light, and power HAL interfaces (`LineageOS/android_hardware_mediatek`) and SEPolicy definitions (`LineageOS/android_device_mediatek_sepolicy_vndr`).
8. **Official Lenovo Open-Source GPL Archive**:
   - **Package**: `lenovo_tab_(tb311fu)_opensource_zui_16.0.10.033_stable_version.tgz`
   - **URL**: `https://download.lenovo.com/consumer/mobiles/lenovo_tab_(tb311fu)_opensource_zui_16.0.10.033_stable_version.tgz`
   - **Scope**: Official kernel source tarball releasing MediaTek downstream peripheral drivers and board device trees.

---

### 8.3 Known Hardware Quirks & Production Solutions

#### Quirk 1: Wi-Fi Out-of-Tree GKI Kernel Module Dependency
- **Symptom**: When booting a custom compiled kernel, the Wi-Fi toggle in Android Settings remains permanently grayed out. `dmesg` reports unknown symbol errors when loading `/vendor_dlkm/lib/modules/wlan_drv_gen4m_6768.ko`.
- **Root Cause**: The proprietary MediaTek Wi-Fi driver is built out-of-tree and dynamically depends on kernel symbols exported by `rfkill` and `libarc4`. If these symbols are compiled built-in (`CONFIG_RFKILL=y`) without module symbol export, or if symbol CRCs mismatch, the driver fails to load.
- **Engineering Fix**:
  1. In `tb311fu_defconfig`, configure `CONFIG_RFKILL=m` and `CONFIG_CRYPTO_LIB_ARC4=m`.
  2. Deploy matching `rfkill.ko` and `libarc4.ko` into the vendor module directory, or utilize the module load shim provided in `soumarcelino/lenovo-tb311fu-wifi-fix-magisk`.

#### Quirk 2: Backlight 0-Nit Display Blackout Floor Clamp
- **Symptom**: Dragging the brightness slider down to 0% (minimum brightness) causes the tablet display panel to turn completely pitch black. The LCD backlight turns off entirely rather than dimming to a readable low level, leading users to believe the tablet has died or locked up.
- **Root Cause**: The MediaTek PWM backlight driver in `drivers/video/backlight/pwm_bl.c` sets the raw PWM duty cycle to 0 when the slider reaches 0, cutting power to the backlight LED array completely.
- **Engineering Fix**:
  Apply the floor clamp patch from `kernel_lenovo_TB311FU`:
  ```c
  /* In drivers/video/backlight/pwm_bl.c */
  #define LENOVO_MIN_PWM_FLOOR 48

  static int pwm_backlight_update_status(struct backlight_device *bd)
  {
      int brightness = bd->props.brightness;

      if (brightness > 0 && brightness < LENOVO_MIN_PWM_FLOOR)
          brightness = LENOVO_MIN_PWM_FLOOR;

      /* Continue standard PWM duty cycle write */
      ...
  }
  ```
  Clamping raw PWM duty cycle to $\ge 48$ ensures the LCD backlight maintains minimum visibility at lowest brightness slider positions.

#### Quirk 3: Dual Stereo Speaker Smart PA Routing & Aurisys Extension
- **Symptom**: On generic GSIs or custom ROM builds lacking MediaTek vendor audio extensions and Awinic Smart PA calibration, speaker playback is quiet, distorted, or drops one channel.
- **Root Cause**: Stock `vendor/etc/audio_param/AudioParamOptions.xml` configures TB311FU with `MTK_AUDIO_NUMBER_OF_SPEAKER=2`, `MTK_AUDIO_NUMBER_OF_MIC=1`, and `MTK_AUDIO_SPEAKER_PATH=smartpa_awinic_aw883xx`, while stock `vendor/etc/audio_policy_configuration.xml` routes stereo speaker output (`AUDIO_CHANNEL_OUT_STEREO`) through the MediaTek IHalAdapter vendor extension and `aw883xx_acf.bin` DSP tuning. *(Note: `AUDIO_CHANNEL_OUT_QUAD` applies to quad-speaker sibling `TB330FU`, not `TB311FU`.)*
- **Engineering Fix**:
  Preserve the stock `device/lenovo/poplar/configs/audio/audio_policy_configuration.xml` (`AUDIO_CHANNEL_OUT_STEREO`), stage `vendor/firmware/aw883xx_acf.bin` + `snd-soc-aw883xx.ko` + `audio_param/*.xml` in `vendor/lenovo/poplar`, and set `ro.audio.ihaladaptervendorextension_enabled=true` in `device/lenovo/poplar/system.prop`:
  ```xml
  <mixPort name="primary output" role="source" flags="AUDIO_OUTPUT_FLAG_PRIMARY AUDIO_OUTPUT_FLAG_FAST">
      <profile name="" format="AUDIO_FORMAT_PCM_32_BIT"
               samplingRates="44100 48000" channelMasks="AUDIO_CHANNEL_OUT_STEREO"/>
      <profile name="" format="AUDIO_FORMAT_PCM_16_BIT"
               samplingRates="44100 48000" channelMasks="AUDIO_CHANNEL_OUT_STEREO"/>
  </mixPort>
  ```

#### Quirk 4: Little Kernel AVB 2.0 32MB Boot Vector Padding
- **Symptom**: Flashing a standard output `boot.img` produced by AOSP or generic mkbootimg results in an immediate **2-second Orange State power-cycle reboot loop**.
- **Root Cause**: MediaTek Little Kernel enforces hardcoded image length and VBMeta header offset validation. If the VBMeta block is not located at byte offset `14,561,280` (`0xDE3000`) and the overall image is not padded to exactly `33,554,432` bytes (32 MiB), LK rejects the kernel.
- **Engineering Fix**:
  Pass all compiled kernel payloads through `tools/assemble_boot_vector.py`:
  ```bash
  python3 tools/assemble_boot_vector.py \
      --kernel arch/arm64/boot/Image.gz \
      --output boot.img
  ```
  The script automatically formats Android Boot Header v4, positions the OEM VBMeta descriptor at offset `0xDE3000`, pads the binary with trailing zeros, and writes the AVB footer at offset `0x1FFFFC0`.

---
*End of Technical Research Document.*
