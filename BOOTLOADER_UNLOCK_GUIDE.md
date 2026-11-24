# Official Bootloader Unlock Guide: Lenovo Tab (TB311FU)

**Target Device**: Lenovo Tab (TB311FU)  
**Device Codename**: `poplar` / `POPLAR_ROW_WIFI`  
**SoC Platform**: MediaTek MT6769 / Helio G85 / Helio G88 (MT8786 family)  
**Architecture**: ARMv8.2-A (Pure 64-bit Userspace `arm64-v8a`, 64-bit Binder IPC)  
**Kernel Baseline**: Linux 6.6 Generic Kernel Image (GKI 2.0)  
**Partition Scheme**: Android Virtual A/B (VAB) with 11.00 GiB Dynamic `super` Partition (EROFS)

---

## 1. Overview & Technical Context

The **Lenovo Tab (TB311FU)** is secured by MediaTek's Little Kernel (LK) bootloader security architecture. Unlike standard Google Pixel or developer-reference hardware where bootloader unlocking is achieved with a bare `fastboot flashing unlock` command, the Lenovo Tab (TB311FU) requires cryptographic authorization.

Attempting to execute an unlock command without authorization results in rejection:
```text
FAILED (remote: 'unknown command' or 'Not allowed')
```

To authorize the unlock process, the Little Kernel validates a hardware-bound **356-byte binary token** (`sn.img`) containing a proprietary magic header, binary control flags, and an ASCII string derived from the tablet's unique bootloader serial hashes (`Bootloader_SN_Part1` and `Bootloader_SN_Part2`).

This guide details the complete, safe, and reproducible workflow to query the serial hashes, generate the exact 356-byte `sn.img` token, flash the authorization payload, and confirm the bootloader unlock.

---

## 2. Requirements & Prerequisites

Before proceeding, ensure you have gathered all necessary hardware, software, and tools:

| Requirement | Details |
| :--- | :--- |
| **Target Device** | Lenovo Tab (TB311FU) with battery charged to at least **50%** |
| **Workstation** | PC running Windows 10/11, Linux (x86_64), or macOS |
| **USB Connection** | High-quality USB Type-C to Type-A/C data cable (connect directly to motherboard USB port; avoid unpowered USB hubs) |
| **Platform Tools** | Google Android SDK Platform-Tools (`adb` and `fastboot`) installed and added to system `PATH` |
| **Python Runtime** | Python 3.8 or higher installed on your workstation (for token generation) |
| **Token Script** | `generate_sn_token.py` (provided in this repository) |
| **USB Drivers** | MediaTek USB VCOM and Google Android Bootloader Interface drivers installed on Windows |
| **Data Backup** | Complete external backup of all personal files, media, and credentials |

---

## 3. Critical Warnings & Risk Disclosures

> [!CAUTION]
> **MANDATORY FACTORY DATA WIPE**  
> Unlocking the bootloader immediately triggers a cryptographic hardware wipe of the `/data` and `/metadata` partitions. Every file, photo, downloaded app, account token, and setting on your tablet will be permanently erased. Back up critical data to external storage or cloud services before executing this procedure.

> [!WARNING]
> **DRM LEVEL DOWNGRADE (WIDEVINE L1 TO L3)**  
> Unlocking the bootloader changes the hardware Verified Boot state from `green` to `orange`. As a result of Android hardware security policies, the Widevine DRM cryptographic keys managed inside the Trusted Execution Environment (TEE) will downgrade from **Widevine Level 1 (L1)** to **Widevine Level 3 (L3)**. Streaming services (e.g., Netflix, Amazon Prime Video, Disney+) will restrict video playback resolution to Standard Definition (SD / 480p).

> [!IMPORTANT]
> **CRITICAL PARTITION PROTECTION: NEVER ERASE NVRAM / NVDATA**  
> Under no circumstances should you ever run `fastboot erase` or flash empty images to factory calibration partitions:
> - `nvram` (Partition 39)
> - `nvdata` (Partition 20)
> - `protect1` (Partition 22) & `protect2` (Partition 23)
> - `proinfo` (Partition 37)
> 
> These partitions house factory RF calibration matrices, Wi-Fi MAC addresses, Bluetooth MAC addresses, and board-level cryptographic identifiers. Corrupting these blocks will destroy wireless connectivity permanently with zero ability to regenerate them remotely.

---

## 4. Step-by-Step Bootloader Unlock Workflow

```
+-----------------------------------------------------------------------------------------+
|                    LENOVO TAB (TB311FU) BOOTLOADER UNLOCK SEQUENCE                      |
+-----------------------------------------------------------------------------------------+
|                                                                                         |
|  [Android OS]                                                                           |
|       │                                                                                 |
|       ├─► 1. Enable Developer Options -> OEM Unlocking + USB Debugging                  |
|       │                                                                                 |
|       └─► 2. Execute: adb reboot bootloader                                             |
|                                                                                         |
|  [Fastboot Mode]                                                                        |
|       │                                                                                 |
|       ├─► 3. Query: fastboot getvar all                                                 |
|       │      Extract: Bootloader_SN_Part1 & Bootloader_SN_Part2 (32 hex chars each)     |
|       │                                                                                 |
|       ├─► 4. Workstation: python generate_sn_token.py <PART1_HEX> <PART2_HEX> sn.img    |
|       │      Synthesizes exact 356-byte cryptographic container                         |
|       │                                                                                 |
|       ├─► 5. Flash: fastboot flash unlock sn.img                                        |
|       │                                                                                 |
|       ├─► 6. Execute: fastboot oem unlock                                               |
|       │      Tablet Display: Press physical [Volume Up] button to confirm               |
|       │                                                                                 |
|       └─► 7. Verify: fastboot getvar unlocked  ==>  "unlocked: yes"                     |
|                                                                                         |
+-----------------------------------------------------------------------------------------+
```

---

### Step 1: Enable Developer Options, OEM Unlocking, and USB Debugging

1. Turn on the **Lenovo Tab (TB311FU)** and boot into the Android operating system.
2. Open the **Settings** application.
3. Scroll down and navigate to **About Tablet**.
4. Locate the entry labeled **Build Number** and tap it **7 consecutive times**. You will see a toast notification confirming:
   ```text
   You are now a developer!
   ```
5. Return to **Settings -> System -> Developer Options**.
6. Locate and toggle **OEM Unlocking** to the **ON** position (`sys.oem_unlock_allowed=1`). When prompted with a confirmation dialog, tap **Enable**.
7. Scroll down and toggle **USB Debugging** to the **ON** position (`persist.sys.usb.config=adb`).
8. Connect the tablet to your computer using a USB-C data cable.
9. Look at the tablet screen: an authorization dialog will appear titled **Allow USB debugging?**. Check the box **Always allow from this computer** and tap **Allow**.

---

### Step 2: Boot into Fastboot Mode

1. Open a terminal (PowerShell, Command Prompt, or bash) on your computer.
2. Verify that ADB recognizes your tablet:
   ```bash
   adb devices
   ```
   *Expected output*:
   ```text
   List of devices attached
   <YOUR_DEVICE_SERIAL>    device
   ```
3. Issue the reboot command to enter the Little Kernel fastboot bootloader:
   ```bash
   adb reboot bootloader
   ```
4. The tablet screen will turn black and display small text in the bottom corner:
   ```text
   => FASTBOOT mode...
   ```
   *(Alternative hardware key combination: Power off the tablet completely. Press and hold **Power + Volume Down** simultaneously until the fastboot screen appears).*
5. Confirm fastboot communication from your terminal:
   ```bash
   fastboot devices
   ```
   *Expected output*:
   ```text
   <YOUR_DEVICE_SERIAL>    fastboot
   ```

---

### Step 3: Query Bootloader Serial Number Hashes

In fastboot mode, query the tablet variables to extract the two 32-character hexadecimal serial hash strings:

```bash
fastboot getvar all
```

Inspect the terminal output for the two lines containing `Bootloader_SN_Part1` and `Bootloader_SN_Part2`:

```text
(bootloader) Bootloader_SN_Part1: <YOUR_BOOTLOADER_SN_PART1>
(bootloader) Bootloader_SN_Part2: <YOUR_BOOTLOADER_SN_PART2>
```

Alternatively, you can query each variable individually:

```bash
fastboot getvar Bootloader_SN_Part1
fastboot getvar Bootloader_SN_Part2
```

> [!TIP]
> Each part consists of **exactly 32 hexadecimal characters** (numbers `0-9` and letters `a-f`). Copy both values accurately without including the variable names or whitespace.

---

### Step 4: Generate `sn.img` Token using `generate_sn_token.py`

The Little Kernel expects an unlock token structured with the exact byte specifications:

#### Binary Token Structure (356 Bytes Total):
- **Magic Header (20 Bytes / Offset `0x000` to `0x013`)**:  
  `b'1a2blenovo3c4d5e\x00\x00\x00\x00'`
- **Binary Control Flag (20 Bytes / Offset `0x014` to `0x027`)**:  
  `b'\x00\x00\x00\x00\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x01\x00\x00\x00'`
- **Concatenated ASCII Serial (64 Bytes / Offset `0x028` to `0x067`)**:  
  Direct concatenation of `Part1` and `Part2` in lowercase ASCII (`full_sn = (part1 + part2).lower()`).
- **Null Byte Padding (252 Bytes / Offset `0x068` to `0x163`)**:  
  `b'\x00' * 252`

Run the included standalone Python script `generate_sn_token.py`:

#### Standard CLI Invocations:
```bash
# Positional syntax:
python generate_sn_token.py <PART1_HEX> <PART2_HEX> sn.img

# Positional syntax (default output is sn.img):
python generate_sn_token.py <PART1_HEX> <PART2_HEX>
```

#### Named Flag Invocations:
```bash
python generate_sn_token.py -1 <PART1_HEX> -2 <PART2_HEX> -o sn.img
```

#### Auto-Detect Mode (Fastboot Device Connected):
```bash
python generate_sn_token.py --auto
```

#### Interactive Prompt Mode:
If run without arguments, the script will guide you interactively:
```bash
python generate_sn_token.py
```

*Terminal Confirmation Output*:
```text
======================================================================
 Lenovo Tab (TB311FU) - Unlock Token Generator Successful
======================================================================
 Output File      : ...\sn.img
 File Size        : 356 bytes (Exact LK Requirement)
 Part 1 (32 chars): <YOUR_BOOTLOADER_SN_PART1>
 Part 2 (32 chars): <YOUR_BOOTLOADER_SN_PART2>
 Combined Serial  : <YOUR_BOOTLOADER_SN_PART1><YOUR_BOOTLOADER_SN_PART2>
 MD5 Checksum     : <GENERATED_CHECKSUM>
 SHA-256 Checksum : <GENERATED_CHECKSUM>
----------------------------------------------------------------------
 Next Steps to Unlock Bootloader:
   1. fastboot flash unlock sn.img
   2. fastboot oem unlock
   3. On the device screen, press Volume Up to confirm unlock.
======================================================================
```

Verify that the output file `sn.img` is created and is **strictly 356 bytes**.

---

### Step 5: Flash Unlock Token

With the tablet connected in fastboot mode, upload the generated `sn.img` token to the bootloader's unlock partition:

```bash
fastboot flash unlock sn.img
```

*Expected Terminal Output*:
```text
Sending 'unlock' (0 KB)                            OKAY [  0.015s]
Writing 'unlock'                            OKAY [  0.021s]
Finished. Total time: 0.042s
```

> [!NOTE]
> Flashing `sn.img` loads and validates the token in volatile bootloader memory. It primes the Little Kernel to accept the subsequent unlock instruction.

---

### Step 6: Execute Unlock Command & On-Screen Confirmation

1. Send the OEM unlock trigger command:
   ```bash
   fastboot oem unlock
   ```

2. **Immediately look at the tablet screen**. The Little Kernel will pause and present a hardware confirmation prompt:
   ```text
   Unlock bootloader?
   
   If you unlock the bootloader, you will be able to install custom
   operating system software on this tablet.
   
   A custom OS is not subject to the same testing as the original
   OS, and can cause your tablet and installed applications to
   stop functioning, or may expose personal data to security risks.
   
   To prevent unauthorized access to your personal data, unlocking
   the bootloader will also delete all personal data from your tablet.
   
   Press the Volume UP button to confirm unlock.
   Press the Volume DOWN button to cancel unlock.
   ```

3. Press the physical **Volume Up** button on the tablet frame.
   - **Volume Up**: Confirms and executes bootloader unlock.
   - **Volume Down**: Cancels unlock and restarts tablet.

4. After pressing **Volume Up**, the bootloader automatically sets the unlock bitfield in the `seccfg` partition, issues a cryptographic format to the `/userdata` partition, and displays confirmation in terminal:
   ```text
   (bootloader) Start unlock flow
   (bootloader) Unlock completed
   OKAY [  8.324s]
   Finished. Total time: 8.325s
   ```

---

### Step 7: Verify Unlock Status

Once the tablet finishes the format, boot back into fastboot mode (or query before rebooting):

```bash
fastboot getvar unlocked
```

*Expected Output*:
```text
unlocked: yes
Finished. Total time: 0.005s
```

You can also run comprehensive variable verification:
```bash
fastboot getvar all
```
Confirm the following security parameters:
- `unlocked: yes` (Bootloader is fully unlocked)
- `secure: no` (Secure boot enforcement bypassed for unsigned partitions)
- `warranty: no` (Warranty void flag registered)

Reboot the tablet into Android OS:
```bash
fastboot reboot
```

#### The "Orange State" Warning Screen
When booting an unlocked MediaTek device, the Little Kernel displays an **Orange State** warning on the screen:
```text
Orange State
Your device has been unlocked and can't be trusted
Your device will boot in 5 seconds
```
This warning screen is standard, expected behavior on unlocked Android devices. After 5 seconds, the system will proceed to boot normally into the Android initial setup wizard.

---

## 5. Emergency Recovery & Stock ROM Restoration

If you ever encounter an issue, bootloop, or wish to restore the factory stock firmware:

### 5.1 Official Recovery: Lenovo Rescue and Smart Assistant (RSA / LMSA)
Lenovo provides the official **Rescue and Smart Assistant (LMSA)** utility for Windows:
1. Download and install **Lenovo Rescue and Smart Assistant** from the official Lenovo Support portal.
2. Launch the application and select **Rescue -> Tablet**.
3. Enter the device model: **Lenovo Tab (TB311FU)**.
4. Download the latest official factory firmware package (e.g., `TB311FU_ROW_OPEN_USER_M1457.5_W_ZUI_17.5.36.508_ST_261024`).
5. Follow the on-screen instructions to enter flashing mode:
   - Power off the tablet completely.
   - Hold **Volume Up + Volume Down** simultaneously while plugging in the USB-C cable.
   - LMSA automatically handshakes with the MediaTek BootROM (BROM) and reflashes all factory partitions.

### 5.2 Low-Level MediaTek SP Flash Tool / BROM Rescue
For advanced users with a soft-bricked device unable to boot into fastboot:
- The stock ROM includes factory MediaTek SP Flash Tool binaries (`SP_Flash_Tool_V5.24_TB311.zip`), official Download Agent (`MTK_AllInOne_DA.bin`), authentication key (`auth_sv5.auth`), and partition scatter map (`MT6768_Android_scatter.txt`).
- Using SP Flash Tool or open-source `mtkclient` in BootROM (BROM) mode (`VID: 0E8D`, `PID: 0003`) allows complete physical partition reflashing and emergency recovery.

### 5.3 Relocking the Bootloader (Optional)
If you need to return the device to locked factory state:
1. Ensure the tablet is running 100% untouched official factory stock firmware on all partitions (Slot A and Slot B), including `boot`, `init_boot`, `vendor_boot`, `dtbo`, `vbmeta*`, and `super`.
2. Boot into fastboot mode:
   ```bash
   adb reboot bootloader
   ```
3. Issue the lock command (verified handlers in stock `lk.img`: `flashing lock` and `oem lock-flash`; `oem lock` alias):
   ```bash
   fastboot flashing lock
   # or: fastboot oem lock
   ```
4. Confirm on the tablet screen with **Volume Up**.
   > [!WARNING]
   > Relocking with modified, rooted, or custom partitions installed will cause an immediate hard brick (AVB verification failure / **Red State**). Only relock when official stock firmware is completely restored. See [`BRICK_RECOVERY_AND_RELOCKING.md`](BRICK_RECOVERY_AND_RELOCKING.md) for full relocking trigger analysis and safe recovery procedures.

---

## 6. Troubleshooting & Frequently Asked Questions (FAQ)

### Q1: `fastboot devices` returns nothing / Device not detected
- **Cause**: Missing or incompatible Windows fastboot drivers.
- **Solution**: Open **Windows Device Manager**. Locate the tablet listed under *Other Devices* (often with a yellow exclamation mark named `Android` or `MediaTek`). Right-click -> *Update Driver* -> *Browse my computer for drivers* -> *Let me pick from a list* -> Select **Android Device** -> Choose **Android Bootloader Interface**.

### Q2: `FAILED (remote: 'Token verify failed')`
- **Cause**: The serial number values in `sn.img` did not match the device's hardware hashes, or the file size was not exactly 356 bytes.
- **Solution**:
  1. Re-query `fastboot getvar all` and check `Bootloader_SN_Part1` and `Bootloader_SN_Part2`.
  2. Confirm each part is 32 hexadecimal characters.
  3. Re-run `python generate_sn_token.py <PART1_HEX> <PART2_HEX> sn.img`.
  4. Ensure `sn.img` is exactly 356 bytes before re-flashing.

### Q3: `FAILED (remote: 'unknown command' or 'Not allowed')`
- **Cause**: OEM Unlocking was not toggled in Developer Options, or `sn.img` was not flashed prior to issuing `fastboot oem unlock`.
- **Solution**: Boot into Android, verify `Settings -> Developer Options -> OEM Unlocking` is active, reboot to fastboot, flash `sn.img`, then run `fastboot oem unlock`.

### Q4: The screen turns off after pressing Volume Up and does not boot
- **Cause**: Normal userdata formatting process on eMMC storage.
- **Solution**: The initial factory reset can take up to 2-3 minutes. Keep the tablet plugged in and do not disconnect the cable or force power off. Once the format is completed, the tablet will boot automatically to the Lenovo splash logo.
