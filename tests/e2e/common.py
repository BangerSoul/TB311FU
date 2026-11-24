"""Common infrastructure, constants, parsers, and base class for Lenovo TB311FU E2E Tests.
Pure Python standard library implementation with zero external dependencies.
"""

from __future__ import annotations

import glob
import hashlib
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
from typing import Any, Dict, List, Optional, Tuple
import unittest
import xml.etree.ElementTree as ET

# ==============================================================================
# CANONICAL PATHS & LOCATIONS
# ==============================================================================

WORKSPACE_ROOT = Path(os.environ.get("WORKSPACE_ROOT", r"c:\Users\iamsh\OneDrive\Desktop\Projects\ArrowOS-TB311FU")).resolve()

# Stock ROM and Tools (Official Lenovo Rescue and Smart Assistant download)
STOCK_ROM_DIR = Path(
    os.environ.get(
        "STOCK_ROM_DIR",
        r"C:\ProgramData\RSA\Download\RomFiles\TB311FU_ROW_OPEN_USER_M1457.5_W_ZUI_17.5.36.508_ST_261024\TB311FU_ROW_OPEN_USER_M1457.5_W_ZUI_17.5.36.508_ST_261024"
    )
).resolve()
STOCK_ROM_IMAGE_DIR = STOCK_ROM_DIR / "image"
STOCK_TOOL_DIR = Path(os.environ.get("STOCK_TOOL_DIR", r"C:\ProgramData\RSA\Download\ToolFiles")).resolve()

# SP Flash Tool Dump Logs
BROM_LOG_DIR = Path(r"C:\ProgramData\SP_FT_Logs\SP_FT_Dump_11-24-2026-17-49-51").resolve()
BROM_LOG_PATH = BROM_LOG_DIR / "BROM_DLL_V5.log"

# Project Workspace Deliverables
RESEARCH_DOC_PATH = WORKSPACE_ROOT / "TB311FU_TECHNICAL_RESEARCH.md"
BRICK_DOC_PATH = WORKSPACE_ROOT / "BRICK_RECOVERY_AND_RELOCKING.md"
UNLOCK_GUIDE_PATH = WORKSPACE_ROOT / "BOOTLOADER_UNLOCK_GUIDE.md"
GENERATE_SN_SCRIPT_PATH = WORKSPACE_ROOT / "generate_sn_token.py"
DEVICE_TREE_DIR = WORKSPACE_ROOT / "device" / "lenovo" / "poplar"
VENDOR_TREE_DIR = WORKSPACE_ROOT / "vendor" / "lenovo" / "poplar"
KERNEL_TREE_DIR = WORKSPACE_ROOT / "kernel" / "lenovo" / "poplar"
LOCAL_MANIFESTS_DIR = WORKSPACE_ROOT / ".repo" / "local_manifests"
LOCAL_MANIFEST_XML_PATH = LOCAL_MANIFESTS_DIR / "poplar.xml"
SN_IMG_PATH = WORKSPACE_ROOT / "sn.img"

# ==============================================================================
# DEVICE & ARCHITECTURAL CONSTANTS (EMPIRICAL TRUTH)
# ==============================================================================

DEVICE_CODENAME = "poplar"
DEVICE_MODEL = "TB311FU"
DEVICE_PRODUCT_MODEL = "mssi_t_64_cn_armv82_wifi"
BOARD_PLATFORM = "tb8786p1_64_k66"
SOC_FAMILY = "MT6768"
SOC_MARKET_NAME = "Helio G85"
SOC_HW_CODE = 0x6768

# Boot & Kernel Invariants
BOOT_IMG_SIZE = 33554432          # 32.0 MiB
BOOT_IMG_SHA256 = "0242C3C915C64099AD3579A6F0A52E085B43046A7C3649CA85F5605129A24E44"
VENDOR_BOOT_IMG_SIZE = 67108864   # 64.0 MiB
VENDOR_BOOT_IMG_SHA256 = "4FCBA71561E081D4C7A9AC48A81D2A8C0D1F4876A90818A1978779E55989CF31"
INIT_BOOT_IMG_SIZE = 8388608      # 8.0 MiB
INIT_BOOT_IMG_SHA256 = "01032C01BAB741CE7BE595D4781EE5B07948E46464EAA82779755A510FE28330"
DTBO_IMG_SIZE = 8388608           # 8.0 MiB
DTBO_IMG_SHA256 = "1ED093A36B0D61096D9E89CEFFB70DE91389967548DA91BB40DCD20F7872F1C1"
SUPER_IMG_SIZE = 7101656360       # Sparse size on disk
SUPER_IMG_SHA256 = "EF6146B5827918E4D70EE07D3E564582229E2D8F948458C79EC538328F4BF1E1"
SUPER_EMPTY_IMG_SIZE = 5288
SUPER_EMPTY_IMG_SHA256 = "7B9911B7867CCD02311E1C84F9F7A4D71B21548E84A0F25E57998E87AC2B0663"
BUILD_PROP_SHA256 = "43E4A3AE171DA1159DD54A4FF5BB8F63C1225E9C823161EF9A5B6D6792F83B2A"

# Dynamic Super Partition Constraints
BOARD_SUPER_PARTITION_SIZE = 11811160064   # 11.00 GiB unsparsed
BOARD_MAIN_SIZE = 11809062912              # 11811160064 - 2097152 (2 MiB liblp metadata overhead)
SUPER_PARTITION_INDEX = 52
USERDATA_PARTITION_INDEX = 53
TOTAL_PHYSICAL_PARTITIONS = 54
EMMC_CAPACITY_BOUND = 62537072640          # 64 GB SKU bound

# Little Kernel (LK) 32MB Boot Vector Invariants
VBMETA_PINNED_OFFSET = 14561280            # 0x00DE3000
VBMETA_PINNED_SIZE = 2432
AVB_FOOTER_OFFSET = 33554368               # 0x01FFFFC0 (32MB - 64 bytes)
AVB_FOOTER_SIZE = 64
AVB_MAGIC = b"AVBf"
BOOT_HEADER_V4_MAGIC = b"ANDROID!"
VENDOR_BOOT_HEADER_V4_MAGIC = b"VNDRBOOT"
EROFS_SUPER_MAGIC_V1 = b"\xe2\xe1\xf5\xe0" # 0xE0F5E1E2
LP_METADATA_GEOMETRY_MAGIC = 0x616C4467
LP_METADATA_HEADER_MAGIC = 0x414C5030

# sn.img Token Structure
SN_IMG_SIZE = 356
SN_IMG_HEADER_MAGIC = (
    b"1a2blenovo3c4d5e\x00\x00\x00\x00"
    b"\x00\x00\x00\x00\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x01\x00\x00\x00"
)
SN_IMG_SERIAL_OFFSET = 40
SN_IMG_SERIAL_LENGTH = 64
SN_IMG_PADDING_OFFSET = 104
SN_IMG_PADDING_LENGTH = 252

# Backlight and Kernel Constraints
MIN_PWM_BACKLIGHT_FLOOR = 48

# BROM USB Hardware IDs
BROM_USB_VID = "0E8D"
BROM_USB_PID = "0003"


# ==============================================================================
# PARSER UTILITIES (PURE PYTHON STDLIB)
# ==============================================================================

class MakefileParser:
    """Parses Android makefile assignments and syntax invariants."""

    @staticmethod
    def parse_vars(filepath: Path | str) -> Dict[str, str]:
        """Extracts variable assignments (:+, :=, +=, ?=, =) handling line continuations."""
        path = Path(filepath)
        if not path.is_file():
            return {}

        content = path.read_text(encoding="utf-8", errors="ignore")
        # Join continuation lines ending with backslash
        lines = re.sub(r"\\\s*\n", " ", content).splitlines()
        variables: Dict[str, str] = {}

        pattern = re.compile(r"^\s*([A-Za-z0-9_]+)\s*(\:\=|\+\=|\?\=|\=)\s*(.*)$")
        for line in lines:
            # Strip inline comments before evaluating variable assignments
            line = line.split("#", 1)[0].strip()
            if not line:
                continue
            m = pattern.match(line)
            if m:
                k, op, v = m.group(1), m.group(2), m.group(3).strip()
                if op == "+=" and k in variables:
                    variables[k] = f"{variables[k]} {v}".strip()
                else:
                    variables[k] = v
        return variables

    @staticmethod
    def count_conditionals(filepath: Path | str) -> Tuple[int, int]:
        """Returns tuple (open_conditionals, close_conditionals)."""
        path = Path(filepath)
        if not path.is_file():
            return 0, 0
        content = path.read_text(encoding="utf-8", errors="ignore")
        opens = len(re.findall(r"^\s*(?:ifeq|ifneq|ifdef|ifndef)\b", content, re.MULTILINE))
        closes = len(re.findall(r"^\s*endif\b", content, re.MULTILINE))
        return opens, closes

    @staticmethod
    def find_bad_line_continuations(filepath: Path | str) -> List[int]:
        """Finds line numbers where backslash is followed by trailing whitespace before newline."""
        path = Path(filepath)
        if not path.is_file():
            return []
        bad_lines = []
        with open(path, "r", encoding="utf-8", errors="ignore", newline="") as f:
            for idx, line in enumerate(f, 1):
                if re.search(r"\\[ \t\r]+$", line.rstrip("\n")):
                    bad_lines.append(idx)
        return bad_lines


class KconfigParser:
    """Parses Linux kernel defconfig and Kconfig configuration files."""

    @staticmethod
    def parse_defconfig(filepath: Path | str) -> Dict[str, str]:
        """Parses defconfig into key-value pairs (e.g. 'y', 'm', 'n', or quoted strings)."""
        path = Path(filepath)
        if not path.is_file():
            return {}
        symbols: Dict[str, str] = {}
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                # Match '# CONFIG_FOO is not set'
                not_set_match = re.match(r"^#\s*(CONFIG_[A-Za-z0-9_]+)\s+is not set", line)
                if not_set_match:
                    symbols[not_set_match.group(1)] = "n"
                    continue
                if line.startswith("#"):
                    continue
                if "=" in line:
                    k, v = line.split("=", 1)
                    symbols[k.strip()] = v.strip().strip('"')
        return symbols


class FstabParser:
    """Parses recovery and vendor fstab files."""

    @staticmethod
    def parse_fstab(filepath: Path | str) -> List[Dict[str, Any]]:
        """Parses fstab entries into structured records."""
        path = Path(filepath)
        if not path.is_file():
            return []
        entries: List[Dict[str, Any]] = []
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                parts = line.split()
                if len(parts) >= 4:
                    source = parts[0]
                    mount_point = parts[1]
                    fs_type = parts[2]
                    mount_flags = parts[3].split(",")
                    fs_mgr_flags = parts[4].split(",") if len(parts) > 4 else []
                    entries.append({
                        "source": source,
                        "mount_point": mount_point,
                        "fs_type": fs_type,
                        "mount_flags": mount_flags,
                        "fs_mgr_flags": fs_mgr_flags,
                    })
        return entries


class PropParser:
    """Parses Android build.prop key-value properties."""

    @staticmethod
    def parse_properties(filepath: Path | str) -> Dict[str, str]:
        path = Path(filepath)
        if not path.is_file():
            return {}
        props: Dict[str, str] = {}
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" in line:
                    k, v = line.split("=", 1)
                    props[k.strip()] = v.strip()
        return props


class BinaryParsers:
    """Parses Android binary images, headers, super metadata, and firmware tokens."""

    @staticmethod
    def parse_boot_header_v4(filepath_or_bytes: Path | bytes | str) -> Dict[str, Any]:
        """Parses Android Boot Image Header v4."""
        if isinstance(filepath_or_bytes, (str, Path)):
            path = Path(filepath_or_bytes)
            if not path.is_file():
                return {}
            with open(path, "rb") as f:
                data = f.read(4096)
        else:
            data = filepath_or_bytes

        if len(data) < 44:
            return {}

        magic, kernel_size, ramdisk_size, os_version, header_size = struct.unpack_from("<8sIIII", data, 0)
        header_version = struct.unpack_from("<I", data, 40)[0]
        return {
            "magic": magic,
            "kernel_size": kernel_size,
            "ramdisk_size": ramdisk_size,
            "os_version": os_version,
            "header_size": header_size,
            "header_version": header_version,
        }

    @staticmethod
    def parse_vendor_boot_header_v4(filepath_or_bytes: Path | bytes | str) -> Dict[str, Any]:
        """Parses Vendor Boot Image Header v4."""
        if isinstance(filepath_or_bytes, (str, Path)):
            path = Path(filepath_or_bytes)
            if not path.is_file():
                return {}
            with open(path, "rb") as f:
                data = f.read(4096)
        else:
            data = filepath_or_bytes

        if len(data) < 2132:
            return {}

        magic, header_version, page_size, kernel_addr, ramdisk_addr = struct.unpack_from("<8sIIII", data, 0)
        vendor_ramdisk_size = struct.unpack_from("<I", data, 24)[0]
        # At byte offset 2096: header_size
        header_size = struct.unpack_from("<I", data, 2096)[0]
        # At byte offset 2100: dtb_size, dtb_addr(8)
        dtb_size = struct.unpack_from("<I", data, 2100)[0]
        dtb_addr = struct.unpack_from("<Q", data, 2104)[0]
        # At offset 2112: table_size, table_entry_num, table_entry_size, bootconfig_size
        table_size = struct.unpack_from("<I", data, 2112)[0]
        table_entry_num = struct.unpack_from("<I", data, 2116)[0]
        table_entry_size = struct.unpack_from("<I", data, 2120)[0]

        return {
            "magic": magic,
            "header_version": header_version,
            "page_size": page_size,
            "vendor_ramdisk_size": vendor_ramdisk_size,
            "header_size": header_size,
            "dtb_size": dtb_size,
            "dtb_addr": dtb_addr,
            "table_size": table_size,
            "table_entry_num": table_entry_num,
            "table_entry_size": table_entry_size,
        }

    @staticmethod
    def parse_vendor_ramdisk_table(filepath: Path | str) -> List[Dict[str, Any]]:
        """Parses Vendor Ramdisk Table entries from vendor_boot.img."""
        path = Path(filepath)
        if not path.is_file():
            return []

        with open(path, "rb") as f:
            hdr = f.read(4096)
            info = BinaryParsers.parse_vendor_boot_header_v4(hdr)
            if not info or info.get("magic") != VENDOR_BOOT_HEADER_V4_MAGIC:
                return []

            page_size = info["page_size"]
            v_rd_size = info["vendor_ramdisk_size"]
            dtb_size = info["dtb_size"]
            table_size = info["table_size"]

            # Calculate offsets aligned to page size
            def align(val: int, p: int) -> int:
                return (val + p - 1) & ~(p - 1)

            rd_offset = page_size
            dtb_offset = rd_offset + align(v_rd_size, page_size)
            tbl_offset = dtb_offset + align(dtb_size, page_size)

            f.seek(tbl_offset)
            tbl_data = f.read(table_size)

        entries: List[Dict[str, Any]] = []
        entry_size = 108
        num_entries = table_size // entry_size
        for i in range(num_entries):
            chunk = tbl_data[i * entry_size : (i + 1) * entry_size]
            if len(chunk) < entry_size:
                break
            r_size, r_offset, r_type = struct.unpack_from("<III", chunk, 0)
            name_raw = chunk[12:44].split(b"\x00", 1)[0]
            name = name_raw.decode("ascii", errors="ignore")
            entries.append({
                "entry_index": i,
                "ramdisk_size": r_size,
                "ramdisk_offset": r_offset,
                "ramdisk_type": r_type,
                "ramdisk_name": name,
            })
        return entries

    @staticmethod
    def parse_lp_metadata(filepath: Path | str) -> Dict[str, Any]:
        """Parses super_empty.img liblp geometry and header metadata."""
        path = Path(filepath)
        if not path.is_file():
            return {}

        with open(path, "rb") as f:
            geom_data = f.read(4096)
            if len(geom_data) < 4:
                return {}
            geom_magic = struct.unpack_from("<I", geom_data, 0)[0]

            f.seek(4096)
            hdr_data = f.read(4096)

        hdr_magic = struct.unpack_from("<I", hdr_data, 0)[0] if len(hdr_data) >= 4 else 0
        part_num = struct.unpack_from("<I", hdr_data, 84)[0] if len(hdr_data) >= 88 else 0
        grp_num = struct.unpack_from("<I", hdr_data, 108)[0] if len(hdr_data) >= 112 else 0
        blk_num = struct.unpack_from("<I", hdr_data, 120)[0] if len(hdr_data) >= 124 else 0

        return {
            "geometry_magic": geom_magic,
            "header_magic": hdr_magic,
            "partitions_num": part_num,
            "groups_num": grp_num,
            "block_devices_num": blk_num,
        }

    @staticmethod
    def parse_avb_footer(filepath: Path | str) -> Dict[str, Any]:
        """Reads AVB 2.0 footer at offset 33554368 of 32MB boot.img."""
        path = Path(filepath)
        if not path.is_file() or path.stat().st_size != BOOT_IMG_SIZE:
            return {}

        with open(path, "rb") as f:
            f.seek(AVB_FOOTER_OFFSET)
            footer = f.read(AVB_FOOTER_SIZE)

        if len(footer) < AVB_FOOTER_SIZE:
            return {}

        magic = footer[:4]
        ver_maj, ver_min = struct.unpack_from("<II", footer, 4)
        orig_img_size = struct.unpack_from("<Q", footer, 12)
        vb_offset = struct.unpack_from("<Q", footer, 20)
        vb_size = struct.unpack_from("<Q", footer, 28)

        return {
            "magic": magic,
            "version_major": ver_maj,
            "version_minor": ver_min,
            "original_image_size": orig_img_size[0],
            "vbmeta_offset": vb_offset[0],
            "vbmeta_size": vb_size[0],
        }

    @staticmethod
    def parse_erofs_magic(filepath: Path | str, offset: int = 1024) -> bytes:
        """Reads filesystem superblock magic at specified offset."""
        path = Path(filepath)
        if not path.is_file() or path.stat().st_size <= offset + 4:
            return b""
        with open(path, "rb") as f:
            f.seek(offset)
            return f.read(4)

    @staticmethod
    def parse_elf_header(filepath: Path | str) -> Dict[str, Any]:
        """Reads ELF magic and class byte (1=32bit, 2=64bit)."""
        path = Path(filepath)
        if not path.is_file() or path.stat().st_size < 16:
            return {}
        with open(path, "rb") as f:
            ident = f.read(16)
        return {
            "magic": ident[:4],
            "ei_class": ident[4] if len(ident) > 4 else 0,
            "ei_data": ident[5] if len(ident) > 5 else 0,
        }

    @staticmethod
    def parse_da_hw_code(da_filepath: Path | str) -> Optional[int]:
        """Scans MTK_AllInOne_DA.bin for MT6768 hardware code (0x6768)."""
        path = Path(da_filepath)
        if not path.is_file():
            return None
        with open(path, "rb") as f:
            data = f.read(4096)
        # Search for little-endian 0x6768: \x68\x67
        idx = data.find(b"\x68\x67")
        if idx != -1:
            return 0x6768
        return None

    @staticmethod
    def parse_54_partitions_from_log(log_path: Path | str) -> List[Dict[str, Any]]:
        """Extracts 54 partitions from BROM_DLL_V5.log diagnostic output."""
        path = Path(log_path)
        if not path.is_file():
            return []

        pattern = re.compile(
            r"\[(\d+)\]:\s*([a-zA-Z0-9_\-]+)\s*,\s*0x([0-9a-fA-F]+)\s*=\s*\(0x([0-9a-fA-F]+)->0x([0-9a-fA-F]+)\)"
        )
        partitions: List[Dict[str, Any]] = []
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                m = pattern.search(line)
                if m:
                    idx = int(m.group(1))
                    name = m.group(2).strip()
                    start_addr = int(m.group(3), 16)
                    # Deduplicate if table printed multiple times in log
                    if any(p["index"] == idx and p["name"] == name for p in partitions):
                        continue
                    partitions.append({
                        "index": idx,
                        "name": name,
                        "start_addr": start_addr,
                    })
        partitions.sort(key=lambda p: p["index"])
        return partitions

    @staticmethod
    def parse_54_partitions_from_doc(doc_path: Path | str) -> List[Dict[str, Any]]:
        """Parses the 54-partition physical layout table in TB311FU_TECHNICAL_RESEARCH.md."""
        path = Path(doc_path)
        if not path.is_file():
            return []

        content = path.read_text(encoding="utf-8", errors="ignore")
        # Match table rows: | **0** | `preloader` | `0x0000000000000000` | 330,648 | ...
        pattern = re.compile(
            r"\|\s*\*\*(\d+)\*\*\s*\|\s*`([^`]+)`\s*\|\s*`?(0x[0-9a-fA-F]+|\-)`?\s*\|\s*([^|]+)\|\s*([^|]+)\|"
        )
        partitions: List[Dict[str, Any]] = []
        for m in pattern.finditer(content):
            idx = int(m.group(1))
            name = m.group(2).strip()
            addr_str = m.group(3).strip()
            size_raw = m.group(4).strip().replace(",", "")
            size_bytes = int(size_raw) if size_raw.isdigit() else 0

            partitions.append({
                "index": idx,
                "name": name,
                "start_addr": addr_str,
                "size_bytes": size_bytes,
            })
        return partitions


class ProprietaryParser:
    """Parses LineageOS proprietary-files.txt entries."""

    @staticmethod
    def strip_entry(raw_line: str) -> str:
        """Strips leading '-', ';args', and 'src:dest' mapping to return the source blob path."""
        entry = raw_line.strip()
        if not entry or entry.startswith("#"):
            return ""
        entry = entry.lstrip("-").strip()
        if ";" in entry:
            entry = entry.split(";", 1)[0].strip()
        if ":" in entry:
            entry = entry.split(":", 1)[0].strip()
        return entry

    @staticmethod
    def parse_entries(filepath: Path | str) -> List[str]:
        """Returns list of cleaned relative blob paths from proprietary-files.txt."""
        path = Path(filepath)
        if not path.is_file():
            return []
        entries: List[str] = []
        for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
            cleaned = ProprietaryParser.strip_entry(line)
            if cleaned:
                entries.append(cleaned)
        return entries


class XmlManifestParser:
    """Parses Android repo local manifest XML files."""

    @staticmethod
    def parse_manifest(filepath: Path | str) -> Dict[str, Any]:
        path = Path(filepath)
        if not path.is_file():
            return {}
        tree = ET.parse(path)
        root = tree.getroot()
        remotes = [
            {
                "name": elem.attrib.get("name", ""),
                "fetch": elem.attrib.get("fetch", ""),
                "revision": elem.attrib.get("revision", ""),
            }
            for elem in root.findall("remote")
        ]
        projects = [
            {
                "path": elem.attrib.get("path", ""),
                "name": elem.attrib.get("name", ""),
                "remote": elem.attrib.get("remote", ""),
                "revision": elem.attrib.get("revision", ""),
            }
            for elem in root.findall("project")
        ]
        default_elem = root.find("default")
        default_attrs = dict(default_elem.attrib) if default_elem is not None else {}
        return {
            "root_tag": root.tag,
            "remotes": remotes,
            "projects": projects,
            "default": default_attrs,
        }


class GitRepoHelper:
    """Inspects local git repository state without modifying repositories."""

    @staticmethod
    def run_git(repo_dir: Path | str, args: List[str]) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["git", "-C", str(repo_dir), *args],
            capture_output=True,
            text=True,
            timeout=15,
        )


# ==============================================================================
# BASE TEST CLASS FOR E2E TEST MODULES
# ==============================================================================

class E2ETestBase(unittest.TestCase):
    """Shared base class providing helpers, path anchors, and diagnostic assertions."""

    WORKSPACE_ROOT = WORKSPACE_ROOT
    STOCK_ROM_DIR = STOCK_ROM_DIR
    STOCK_ROM_IMAGE_DIR = STOCK_ROM_IMAGE_DIR
    RESEARCH_DOC_PATH = RESEARCH_DOC_PATH
    BRICK_DOC_PATH = BRICK_DOC_PATH
    UNLOCK_GUIDE_PATH = UNLOCK_GUIDE_PATH
    GENERATE_SN_SCRIPT_PATH = GENERATE_SN_SCRIPT_PATH
    DEVICE_TREE_DIR = DEVICE_TREE_DIR
    VENDOR_TREE_DIR = VENDOR_TREE_DIR
    KERNEL_TREE_DIR = KERNEL_TREE_DIR
    LOCAL_MANIFESTS_DIR = LOCAL_MANIFESTS_DIR
    LOCAL_MANIFEST_XML_PATH = LOCAL_MANIFEST_XML_PATH
    SN_IMG_PATH = SN_IMG_PATH
    BROM_LOG_PATH = BROM_LOG_PATH
    PYTHON_EXE = sys.executable

    @classmethod
    def compute_sha256(cls, filepath: Path | str) -> str:
        """Calculates uppercase SHA256 hex string for a given file."""
        path = Path(filepath)
        h = hashlib.sha256()
        with open(path, "rb") as f:
            while chunk := f.read(1024 * 1024):
                h.update(chunk)
        return h.hexdigest().upper()

    @classmethod
    def compute_md5(cls, filepath: Path | str) -> str:
        """Calculates uppercase MD5 hex string for a given file."""
        path = Path(filepath)
        h = hashlib.md5()
        with open(path, "rb") as f:
            while chunk := f.read(1024 * 1024):
                h.update(chunk)
        return h.hexdigest().upper()

    @classmethod
    def read_bytes_slice(cls, filepath: Path | str, offset: int, length: int) -> bytes:
        """Reads a specific slice of bytes from a binary file."""
        path = Path(filepath)
        with open(path, "rb") as f:
            f.seek(offset)
            return f.read(length)

    def require_deliverable(
        self,
        filepath: Path | str,
        milestone: str = "Downstream",
        description: str = "Required file"
    ) -> Path:
        """Checks for existence of a deliverable file.
        If the file is not yet created by a parallel track milestone,
        either skips cleanly with a diagnostic reason (default) or fails if STRICT_MODE is set.
        """
        path = Path(filepath)
        if not path.exists():
            strict = os.environ.get("E2E_STRICT_MODE", "0") == "1"
            msg = (
                f"[PENDING MILESTONE {milestone}] {description} '{path.name}' "
                f"is not yet present on disk at '{path}' (pending completion by implementation track)."
            )
            if strict:
                self.fail(msg)
            else:
                self.skipTest(msg)
        return path

    def assert_no_stubs(self, filepath: Path | str) -> None:
        """Enforces genuine implementation: forbids dummy stubs, TODO mocks, and empty files."""
        path = Path(filepath)
        self.assertTrue(path.is_file(), f"Target file '{path}' does not exist.")
        self.assertGreater(path.stat().st_size, 0, f"Anti-cheating violation: '{path}' is a 0-byte stub.")

        banned_tokens = [
            "TODO: implement",
            "pass  # stub",
            "return true; // fake",
            "MOCK_IMPLEMENTATION",
            "STUB_FUNCTION",
        ]
        content = path.read_text(encoding="utf-8", errors="ignore")
        for token in banned_tokens:
            self.assertNotIn(
                token,
                content,
                f"Anti-cheating violation: Found forbidden stub token '{token}' in '{path.name}'."
            )

    def assert_strict_newline(self, filepath: Path | str) -> None:
        """Verifies that a text configuration file terminates with a standard newline."""
        path = Path(filepath)
        self.assertTrue(path.is_file(), f"File '{path}' does not exist.")
        with open(path, "rb") as f:
            f.seek(-1, os.SEEK_END)
            last_byte = f.read(1)
        self.assertEqual(
            last_byte,
            b"\n",
            f"POSIX EOF violation: File '{path.name}' does not terminate with newline."
        )
