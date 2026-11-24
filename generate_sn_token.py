#!/usr/bin/env python3
"""
================================================================================
Lenovo Tab (TB311FU) - Little Kernel (LK) Bootloader Unlock Token Generator
================================================================================

Device Target : Lenovo Tab (TB311FU)
Codename      : poplar / POPLAR_ROW_WIFI
SoC Platform  : MediaTek MT6769 / Helio G85 / Helio G88 (MT8786 family)
Binary Output : sn.img (strictly 356 bytes)

Description:
  This script synthesizes the exact 356-byte Little Kernel (LK) bootloader
  unlock token (`sn.img`) required by Lenovo Tab (TB311FU) devices to authorize
  the `fastboot oem unlock` sequence.

Binary Token Layout (356 Bytes Total):
  - Offset 0x000 - 0x013 (20 Bytes): Magic Header:
    b'1a2blenovo3c4d5e\\x00\\x00\\x00\\x00'
  - Offset 0x014 - 0x027 (20 Bytes): Binary Flag:
    b'\\x00\\x00\\x00\\x00\\x01\\x00\\x00\\x00\\x00\\x00\\x00\\x00\\x00\\x00\\x00\\x00\\x01\\x00\\x00\\x00'
  - Offset 0x028 - 0x067 (64 Bytes): Concatenated ASCII Serial:
    Part1 (32 hex characters) + Part2 (32 hex characters), lowercase
  - Offset 0x068 - 0x163 (252 Bytes): Null Byte Padding:
    b'\\x00' * 252

Usage:
  python generate_sn_token.py <PART1_HEX> <PART2_HEX> [output_file]
  python generate_sn_token.py -1 <PART1_HEX> -2 <PART2_HEX> [-o output_file]
  python generate_sn_token.py --auto [-o output_file]
  python generate_sn_token.py (auto-detects if fastboot device connected, else interactive prompt)
================================================================================
"""

import argparse
import hashlib
import os
import re
import shutil
import subprocess
import sys
from typing import Optional, Tuple

# Token Structure Constants
TOKEN_TOTAL_SIZE: int = 356
TOKEN_MAGIC_HEADER: bytes = b"1a2blenovo3c4d5e\x00\x00\x00\x00"  # 20 bytes
TOKEN_BINARY_FLAG: bytes = (
    b"\x00\x00\x00\x00\x01\x00\x00\x00"
    b"\x00\x00\x00\x00\x00\x00\x00\x00"
    b"\x01\x00\x00\x00"
)  # 20 bytes
TOKEN_SERIAL_LENGTH: int = 64  # 64 ASCII bytes (Part1: 32 chars + Part2: 32 chars)
TOKEN_PADDING_SIZE: int = (
    TOKEN_TOTAL_SIZE - len(TOKEN_MAGIC_HEADER) - len(TOKEN_BINARY_FLAG) - TOKEN_SERIAL_LENGTH
)  # 252 bytes


def find_fastboot_path() -> Optional[str]:
    """
    Finds the fastboot executable from system PATH or common installation paths.
    """
    cmd = shutil.which("fastboot")
    if cmd:
        return cmd
    common_paths = [
        r"C:\Program Files\Software Fix\fastboot.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Android\Sdk\platform-tools\fastboot.exe"),
        r"C:\platform-tools\fastboot.exe",
        "/usr/bin/fastboot",
        "/usr/local/bin/fastboot",
    ]
    for p in common_paths:
        if os.path.isfile(p):
            return p
    return None


def clean_hex_part(raw_input: str, part_name: str = "Part") -> str:
    """
    Cleans raw fastboot output or user input string:
    - Strips surrounding whitespace and quotes.
    - Strips fastboot log prefixes (e.g. 'Bootloader_SN_Part1:', '(bootloader)', etc.).
    - Strips '0x' hex prefix if present.
    - Converts string to lowercase hexadecimal.
    """
    cleaned = raw_input.strip().strip("'\"")

    # Match and remove known fastboot prefixes like '(bootloader) Bootloader_SN_Part1: <val>'
    if ":" in cleaned:
        cleaned = cleaned.split(":", 1)[1].strip()

    # Remove any stray fastboot tags
    cleaned = re.sub(r"^\(bootloader\)\s*", "", cleaned, flags=re.IGNORECASE).strip()

    # Strip 0x prefix if present
    if cleaned.lower().startswith("0x"):
        cleaned = cleaned[2:]

    # Remove internal whitespace if user copy-pasted with spaces
    cleaned = re.sub(r"\s+", "", cleaned)

    # Convert to lowercase
    cleaned = cleaned.lower()

    # Validate hexadecimal charset
    if not re.fullmatch(r"[0-9a-f]{32}", cleaned):
        raise ValueError(
            f"Invalid {part_name}: Expected exactly 32 hexadecimal characters. "
            f"Received ({len(cleaned)} characters): '{cleaned}'"
        )

    return cleaned


def autodetect_fastboot_parts(fastboot_bin: Optional[str] = None) -> Optional[Tuple[str, str]]:
    """
    Attempts to auto-detect Bootloader_SN_Part1 and Bootloader_SN_Part2
    from a connected device in fastboot mode.
    Returns (part1, part2) tuple or None if detection fails.
    """
    if not fastboot_bin:
        fastboot_bin = find_fastboot_path()
    if not fastboot_bin:
        return None

    try:
        # Check if any device is connected in fastboot mode first
        dev_res = subprocess.run(
            [fastboot_bin, "devices"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        devices_output = (dev_res.stdout or "") + (dev_res.stderr or "")
        devices = [
            line.strip()
            for line in devices_output.splitlines()
            if line.strip() and "fastboot" in line
        ]
        if not devices:
            return None

        p1: Optional[str] = None
        p2: Optional[str] = None

        # Query individual getvar variables
        res1 = subprocess.run(
            [fastboot_bin, "getvar", "Bootloader_SN_Part1"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        out1 = (res1.stdout or "") + "\n" + (res1.stderr or "")
        for line in out1.splitlines():
            if "Bootloader_SN_Part1" in line:
                try:
                    p1 = clean_hex_part(line, "Bootloader_SN_Part1")
                    break
                except ValueError:
                    pass

        res2 = subprocess.run(
            [fastboot_bin, "getvar", "Bootloader_SN_Part2"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        out2 = (res2.stdout or "") + "\n" + (res2.stderr or "")
        for line in out2.splitlines():
            if "Bootloader_SN_Part2" in line:
                try:
                    p2 = clean_hex_part(line, "Bootloader_SN_Part2")
                    break
                except ValueError:
                    pass

        # If not found via individual getvars, try getvar all
        if not p1 or not p2:
            res_all = subprocess.run(
                [fastboot_bin, "getvar", "all"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            out_all = (res_all.stdout or "") + "\n" + (res_all.stderr or "")
            for line in out_all.splitlines():
                if not p1 and "Bootloader_SN_Part1" in line:
                    try:
                        p1 = clean_hex_part(line, "Bootloader_SN_Part1")
                    except ValueError:
                        pass
                if not p2 and "Bootloader_SN_Part2" in line:
                    try:
                        p2 = clean_hex_part(line, "Bootloader_SN_Part2")
                    except ValueError:
                        pass

        if p1 and p2:
            return p1, p2
    except Exception:
        return None

    return None


def generate_token_bytes(part1_hex: str, part2_hex: str) -> bytes:
    """
    Constructs and validates the 356-byte unlock token buffer.
    """
    clean_p1 = clean_hex_part(part1_hex, "Bootloader_SN_Part1")
    clean_p2 = clean_hex_part(part2_hex, "Bootloader_SN_Part2")

    full_sn = clean_p1 + clean_p2
    if len(full_sn) != TOKEN_SERIAL_LENGTH:
        raise ValueError(
            f"Combined serial length mismatch: Expected {TOKEN_SERIAL_LENGTH} characters, "
            f"got {len(full_sn)}"
        )

    serial_bytes = full_sn.encode("ascii")
    null_padding = b"\x00" * TOKEN_PADDING_SIZE

    token = TOKEN_MAGIC_HEADER + TOKEN_BINARY_FLAG + serial_bytes + null_padding

    if len(token) != TOKEN_TOTAL_SIZE:
        raise ValueError(
            f"Generated token size mismatch! Expected {TOKEN_TOTAL_SIZE} bytes, "
            f"got {len(token)} bytes."
        )

    return token


def write_unlock_token(
    part1_hex: str,
    part2_hex: str,
    output_path: str = "sn.img",
    verbose: bool = True,
) -> bytes:
    """
    Generates and writes the token to output_path. Returns the generated bytes.
    """
    token_bytes = generate_token_bytes(part1_hex, part2_hex)

    # Ensure parent directory exists if specified in output path
    output_dir = os.path.dirname(output_path)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)

    with open(output_path, "wb") as f:
        f.write(token_bytes)

    sha256_hash = hashlib.sha256(token_bytes).hexdigest()
    md5_hash = hashlib.md5(token_bytes).hexdigest()

    if verbose:
        print("\n" + "=" * 70)
        print(" Lenovo Tab (TB311FU) - Unlock Token Generator Successful")
        print("=" * 70)
        print(f" Output File      : {os.path.abspath(output_path)}")
        print(f" File Size        : {len(token_bytes)} bytes (Exact LK Requirement)")
        print(f" Part 1 (32 chars): {clean_hex_part(part1_hex)}")
        print(f" Part 2 (32 chars): {clean_hex_part(part2_hex)}")
        print(f" Combined Serial  : {clean_hex_part(part1_hex) + clean_hex_part(part2_hex)}")
        print(f" MD5 Checksum     : {md5_hash}")
        print(f" SHA-256 Checksum : {sha256_hash}")
        print("-" * 70)
        print(" Next Steps to Unlock Bootloader:")
        print(f"   1. fastboot flash unlock {output_path}")
        print("   2. fastboot oem unlock")
        print("   3. On the device screen, press Volume Up to confirm unlock.")
        print("=" * 70 + "\n")

    return token_bytes


def prompt_interactive() -> Tuple[str, str, str]:
    """
    Interactively prompts the user for Bootloader_SN_Part1 and Part2.
    """
    print("=" * 70)
    print(" Lenovo Tab (TB311FU) - Bootloader Unlock Token Generator")
    print(" Device Codename: poplar / POPLAR_ROW_WIFI")
    print("=" * 70)
    print("To obtain your serial parts, execute in fastboot mode:")
    print("  fastboot getvar all")
    print("and locate 'Bootloader_SN_Part1' and 'Bootloader_SN_Part2'.\n")

    while True:
        try:
            raw_p1 = input("Enter Bootloader_SN_Part1 (32 hex characters): ").strip()
            p1 = clean_hex_part(raw_p1, "Bootloader_SN_Part1")
            break
        except ValueError as e:
            print(f" [!] {e}. Please try again.\n")

    while True:
        try:
            raw_p2 = input("Enter Bootloader_SN_Part2 (32 hex characters): ").strip()
            p2 = clean_hex_part(raw_p2, "Bootloader_SN_Part2")
            break
        except ValueError as e:
            print(f" [!] {e}. Please try again.\n")

    out_file = input("Enter output filename [default: sn.img]: ").strip()
    if not out_file:
        out_file = "sn.img"

    return p1, p2, out_file


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate 356-byte Little Kernel bootloader unlock token (sn.img) for Lenovo Tab (TB311FU)."
    )
    parser.add_argument(
        "positional_parts",
        nargs="*",
        help="Optional positional arguments: <PART1_HEX> <PART2_HEX> [output_file]",
    )
    parser.add_argument(
        "-1",
        "--part1",
        dest="part1",
        help="Bootloader_SN_Part1 (32 hex characters)",
    )
    parser.add_argument(
        "-2",
        "--part2",
        dest="part2",
        help="Bootloader_SN_Part2 (32 hex characters)",
    )
    parser.add_argument(
        "-a",
        "--auto",
        action="store_true",
        help="Attempt to auto-detect Bootloader_SN_Part1 and Part2 from a connected fastboot device",
    )
    parser.add_argument(
        "-o",
        "--output",
        dest="output",
        default="sn.img",
        help="Output token image path (default: sn.img)",
    )

    args = parser.parse_args()

    # Determine input sources:
    p1: Optional[str] = args.part1
    p2: Optional[str] = args.part2
    out_file: str = args.output

    if args.positional_parts:
        if len(args.positional_parts) >= 1 and not p1:
            p1 = args.positional_parts[0]
        if len(args.positional_parts) >= 2 and not p2:
            p2 = args.positional_parts[1]
        if len(args.positional_parts) >= 3 and args.output == "sn.img":
            out_file = args.positional_parts[2]

    # If --auto explicitly requested
    if args.auto:
        print("[*] Probing for connected fastboot device...")
        detected = autodetect_fastboot_parts()
        if detected:
            p1, p2 = detected
            print("[+] Successfully auto-detected bootloader serial hashes from fastboot device!")
        else:
            print(
                "[!] Auto-detection failed: No fastboot device detected or serial variables unavailable.",
                file=sys.stderr,
            )
            sys.exit(1)

    # If parameters not provided via CLI, check for auto-detection first if device is connected
    if not p1 or not p2:
        fastboot_path = find_fastboot_path()
        if fastboot_path:
            detected = autodetect_fastboot_parts(fastboot_path)
            if detected:
                p1, p2 = detected
                print("[+] Detected fastboot device! Auto-retrieved Bootloader_SN_Part1 and Part2.")

    # If still not provided, enter interactive prompt or exit if non-interactive
    if not p1 or not p2:
        if sys.stdin.isatty():
            p1, p2, out_file = prompt_interactive()
        else:
            parser.print_help()
            print("\nError: Bootloader_SN_Part1 and Bootloader_SN_Part2 are required.")
            sys.exit(1)

    try:
        write_unlock_token(p1, p2, output_path=out_file)
    except Exception as err:
        print(f"\n[!] Error: {err}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
