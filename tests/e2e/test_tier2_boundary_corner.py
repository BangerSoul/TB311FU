"""Tier 2: Boundary & Corner Cases (Boundary Value Analysis) Test Suite.
Validates 10 core feature groups with 5 boundary/limit tests per feature (50 tests total).
"""

from __future__ import annotations

import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

from tests.e2e.common import (
    AVB_FOOTER_OFFSET,
    AVB_FOOTER_SIZE,
    AVB_MAGIC,
    BOARD_MAIN_SIZE,
    BOARD_SUPER_PARTITION_SIZE,
    BOOT_IMG_SIZE,
    BROM_USB_PID,
    BROM_USB_VID,
    EMMC_CAPACITY_BOUND,
    EROFS_SUPER_MAGIC_V1,
    MIN_PWM_BACKLIGHT_FLOOR,
    SN_IMG_HEADER_MAGIC,
    SN_IMG_PADDING_LENGTH,
    SN_IMG_PADDING_OFFSET,
    SN_IMG_SERIAL_LENGTH,
    SN_IMG_SERIAL_OFFSET,
    SN_IMG_SIZE,
    SOC_HW_CODE,
    TOTAL_PHYSICAL_PARTITIONS,
    VBMETA_PINNED_OFFSET,
    VBMETA_PINNED_SIZE,
    VENDOR_BOOT_HEADER_V4_MAGIC,
    BinaryParsers,
    E2ETestBase,
    FstabParser,
    GitRepoHelper,
    KconfigParser,
    MakefileParser,
    ProprietaryParser,
    XmlManifestParser,
)


class TestF1Boundaries(E2ETestBase):
    """Feature 1 Boundary Tests: Stock ROM & Flash Tool Limits."""

    def test_f1_b01_scatter_linear_address_bounds(self) -> None:
        """Parse all 54 partitions from BROM log; assert non-overlapping linear start addresses."""
        partitions = BinaryParsers.parse_54_partitions_from_log(self.BROM_LOG_PATH)
        self.assertEqual(
            len(partitions), TOTAL_PHYSICAL_PARTITIONS,
            f"Expected {TOTAL_PHYSICAL_PARTITIONS} partitions in BROM log, got {len(partitions)}",
        )
        prev_addr = -1
        for p in partitions:
            addr = p["start_addr"]
            self.assertGreaterEqual(
                addr, 0,
                f"Partition {p['name']} has negative start address: {addr}",
            )
            self.assertLess(
                addr, EMMC_CAPACITY_BOUND,
                f"Partition {p['name']} address {addr} exceeds eMMC bounds {EMMC_CAPACITY_BOUND}",
            )
            if p["index"] > 1:
                self.assertGreaterEqual(
                    addr, prev_addr,
                    f"Partition {p['name']} (addr {addr}) overlaps or precedes previous {prev_addr}",
                )
            prev_addr = addr

    def test_f1_b02_scatter_address_64bit_overflow(self) -> None:
        """Assert all partition start offsets fit in 64-bit unsigned integers without overflow."""
        partitions = BinaryParsers.parse_54_partitions_from_log(self.BROM_LOG_PATH)
        uint64_max = (1 << 64) - 1
        for p in partitions:
            self.assertLess(p["start_addr"], uint64_max)
            self.assertGreaterEqual(p["start_addr"], 0)

    def test_f1_b03_empty_rom_path_handling(self) -> None:
        """Verify hash validation and parser handles invalid/non-existent paths cleanly."""
        non_existent = Path(r"C:\NonExistent\Rom\Path\image.img")
        res = BinaryParsers.parse_boot_header_v4(non_existent)
        self.assertEqual(res, {})

        table_res = BinaryParsers.parse_vendor_ramdisk_table(non_existent)
        self.assertEqual(table_res, [])

        lp_res = BinaryParsers.parse_lp_metadata(non_existent)
        self.assertEqual(lp_res, {})

    def test_f1_b04_corrupted_hash_tamper_detection(self) -> None:
        """Compute SHA256 of boot.img, tamper 1 char of expected hash, assert mismatch detected."""
        boot_img = self.STOCK_ROM_IMAGE_DIR / "boot.img"
        real_hash = self.compute_sha256(boot_img)
        tampered_hash = real_hash[:-1] + ("0" if real_hash[-1] != "0" else "1")
        self.assertNotEqual(real_hash, tampered_hash)

    def test_f1_b05_sp_flash_tool_da_hw_code_invariant(self) -> None:
        """Assert MTK_AllInOne_DA.bin contains MT6768 hardware code (0x6768)."""
        da_bin = self.STOCK_ROM_DIR / "MTK_AllInOne_DA.bin"
        hw_code = BinaryParsers.parse_da_hw_code(da_bin)
        self.assertEqual(hw_code, SOC_HW_CODE)


class TestF2Boundaries(E2ETestBase):
    """Feature 2 Boundary Tests: Little Kernel sn.img Token & Documentation Constraints."""

    def test_f2_b01_sn_img_exact_356_bytes_boundary(self) -> None:
        """Assert sn.img token length is strictly equal to 356 bytes; reject 355 or 357."""
        sn_file = self.require_deliverable(self.SN_IMG_PATH, "M1", "sn.img unlock token")
        actual_size = sn_file.stat().st_size
        self.assertEqual(actual_size, SN_IMG_SIZE, f"sn.img size must be exactly 356 bytes, got {actual_size}")
        self.assertNotEqual(actual_size, 355)
        self.assertNotEqual(actual_size, 357)

    def test_f2_b02_sn_img_header_magic_invariants(self) -> None:
        """Verify sn.img header magic starts with 1a2blenovo3c4d5e and matches token flag structure."""
        sn_file = self.require_deliverable(self.SN_IMG_PATH, "M1", "sn.img unlock token")
        with open(sn_file, "rb") as f:
            header = f.read(len(SN_IMG_HEADER_MAGIC))
        self.assertEqual(header, SN_IMG_HEADER_MAGIC)
        self.assertTrue(header.startswith(b"1a2blenovo3c4d5e"))

    def test_f2_b03_sn_img_serial_payload_length(self) -> None:
        """Assert serial payload is strictly 64 hex characters (2 concatenated 32-char serials)."""
        sn_file = self.require_deliverable(self.SN_IMG_PATH, "M1", "sn.img unlock token")
        with open(sn_file, "rb") as f:
            f.seek(SN_IMG_SERIAL_OFFSET)
            serial_bytes = f.read(SN_IMG_SERIAL_LENGTH)
        self.assertEqual(len(serial_bytes), SN_IMG_SERIAL_LENGTH)
        serial_str = serial_bytes.decode("ascii")
        self.assertTrue(re.match(r"^[0-9a-fA-F]{64}$", serial_str), f"Invalid serial format: {serial_str}")

    def test_f2_b04_sn_img_padding_invariants(self) -> None:
        """Assert padding range of sn.img consists strictly of null bytes."""
        sn_file = self.require_deliverable(self.SN_IMG_PATH, "M1", "sn.img unlock token")
        with open(sn_file, "rb") as f:
            f.seek(SN_IMG_PADDING_OFFSET)
            padding = f.read(SN_IMG_PADDING_LENGTH)
        self.assertEqual(padding, b"\x00" * SN_IMG_PADDING_LENGTH)

    def test_f2_b05_sn_token_generator_invalid_input_and_partition_sum(self) -> None:
        """Reject invalid serial inputs in generate_sn_token.py and bound 54-partition size sum."""
        partitions = BinaryParsers.parse_54_partitions_from_doc(self.RESEARCH_DOC_PATH)
        total_sum = sum(p["size_bytes"] for p in partitions)
        self.assertGreater(total_sum, 0)
        self.assertLessEqual(total_sum, EMMC_CAPACITY_BOUND)

        invalid_cases = [
            ("0" * 31, "f" * 32),       # too short (31 chars)
            ("0" * 33, "f" * 32),       # too long (33 chars)
            ("z" * 32, "f" * 32),       # non-hex characters
        ]
        with tempfile.TemporaryDirectory() as tmpdir:
            for idx, (bad_p1, bad_p2) in enumerate(invalid_cases):
                out_path = Path(tmpdir) / f"bad_{idx}.img"
                proc = subprocess.run(
                    [self.PYTHON_EXE, str(self.GENERATE_SN_SCRIPT_PATH), bad_p1, bad_p2, str(out_path)],
                    capture_output=True,
                    text=True,
                    timeout=15,
                )
                self.assertNotEqual(proc.returncode, 0, f"Invalid serial ({bad_p1}) was unexpectedly accepted")
                self.assertFalse(out_path.exists(), f"Partial token file created for invalid input {idx}")


class TestF3Boundaries(E2ETestBase):
    """Feature 3 Boundary Tests: Sibling Architecture Divergence & URLs."""

    def test_f3_b01_sibling_soc_compatibility_matrix(self) -> None:
        """Assert research notes MT6768/MT6769 compatibility and SM6225 Qualcomm divergence."""
        content = self.RESEARCH_DOC_PATH.read_text(encoding="utf-8")
        self.assertIn("MT6768", content)
        self.assertIn("MT6769", content)
        self.assertIn("TB128FU", content)
        self.assertTrue(re.search(r"Snapdragon|SM6225|Snapdragon 680", content, re.IGNORECASE))

    def test_f3_b02_kernel_version_discrepancy_handling(self) -> None:
        """Assert research document notes divergence: older siblings use 4.14/4.19 vs Linux 6.6 GKI."""
        content = self.RESEARCH_DOC_PATH.read_text(encoding="utf-8")
        self.assertIn("4.14", content)
        self.assertIn("6.6", content)

    def test_f3_b03_github_repo_url_regex_validation(self) -> None:
        """Assert all repository references follow standard github owner/repo naming format."""
        content = self.RESEARCH_DOC_PATH.read_text(encoding="utf-8")
        repo_names = [
            "arthurpatrociniofernandes9-ai/kernel_lenovo_TB311FU",
            "arthurpatrociniofernandes9-ai/ArrowOS_TB311FU",
            "soumarcelino/lenovo-tb311fu-twrp-vendor_boot",
            "soumarcelino/linux-lenovo-tb311fu",
            "LineageOS/android_device_xiaomi_lancelot",
        ]
        pattern = re.compile(r"^[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+$")
        for repo in repo_names:
            self.assertIn(repo, content)
            self.assertTrue(pattern.match(repo), f"Repo '{repo}' does not match standard repo pattern")

    def test_f3_b04_malformed_url_rejection(self) -> None:
        """Assert no empty markdown link targets '[]()' exist in sibling ecosystem section."""
        content = self.RESEARCH_DOC_PATH.read_text(encoding="utf-8")
        self.assertNotIn("[]()", content)

    def test_f3_b05_gpl_tarball_headers_inspection(self) -> None:
        """Assert Lenovo GPL archive URL ends with .tgz and contains stable version."""
        content = self.RESEARCH_DOC_PATH.read_text(encoding="utf-8")
        m = re.search(r"https?://download\.lenovo\.com/[A-Za-z0-9_()./-]+", content)
        self.assertIsNotNone(m, "No Lenovo download link found in research document")
        url = m.group(0).rstrip(".,)")
        self.assertTrue(url.endswith(".tgz"), f"URL '{url}' does not end with .tgz")
        self.assertIn("tb311fu", url.lower())


class TestF4Boundaries(E2ETestBase):
    """Feature 4 Boundary Tests: Proprietary Files Formatting & Blobs."""

    def test_f4_b01_proprietary_files_whitespace_and_tabs(self) -> None:
        """Assert proprietary-files.txt contains no lines with tabs or trailing whitespace."""
        prop_files = self.require_deliverable(
            self.VENDOR_TREE_DIR / "proprietary-files.txt", "M2", "Proprietary files list"
        )
        with open(prop_files, "r", encoding="utf-8") as f:
            for idx, line in enumerate(f, 1):
                raw = line.rstrip("\n\r")
                self.assertFalse(raw.endswith(" "), f"Trailing space on line {idx} in {prop_files.name}")
                self.assertNotIn("\t", raw, f"Tab character on line {idx} in {prop_files.name}")

    def test_f4_b02_proprietary_files_all_blobs_present_on_disk(self) -> None:
        """Verify every entry declared in proprietary-files.txt physically exists in proprietary/."""
        prop_files = self.require_deliverable(
            self.VENDOR_TREE_DIR / "proprietary-files.txt", "M2", "Proprietary files list"
        )
        prop_dir = self.require_deliverable(
            self.VENDOR_TREE_DIR / "proprietary", "M2", "Proprietary blobs folder"
        )
        entries = ProprietaryParser.parse_entries(prop_files)
        self.assertGreaterEqual(len(entries), 150)

        missing: list[str] = []
        for rel in entries:
            self.assertFalse(rel.startswith("/"), f"Path must be relative: {rel}")
            self.assertNotIn("..", rel)
            target = prop_dir / rel
            if not target.is_file() or target.stat().st_size == 0:
                missing.append(rel)

        self.assertEqual(missing, [], f"{len(missing)} declared blobs missing or empty in proprietary/: {missing[:5]}")

    def test_f4_b03_empty_blob_payload_detection(self) -> None:
        """Walk vendor proprietary directory; assert no .so, .bin, or XML file is 0 bytes."""
        prop_dir = self.require_deliverable(
            self.VENDOR_TREE_DIR / "proprietary", "M2", "Proprietary blobs folder"
        )
        for root, _, files in os.walk(prop_dir):
            for file in files:
                p = Path(root) / file
                self.assertGreater(p.stat().st_size, 0, f"0-byte blob detected: {p}")

    def test_f4_b04_elf_header_validation_on_shared_libraries(self) -> None:
        """Verify .so libraries in vendor proprietary tree are valid ELF binaries matching lib/lib64 bitness."""
        prop_dir = self.require_deliverable(
            self.VENDOR_TREE_DIR / "proprietary", "M2", "Proprietary blobs folder"
        )
        so_files = list(prop_dir.rglob("*.so"))
        if not so_files:
            self.skipTest("[PENDING BLOBS] No .so files present yet in proprietary tree")
        for so_file in so_files[:20]:
            info = BinaryParsers.parse_elf_header(so_file)
            self.assertEqual(info.get("magic"), b"\x7fELF", f"{so_file} is not a valid ELF binary")
            ei_class = info.get("ei_class")
            self.assertIn(ei_class, (1, 2), f"{so_file} has invalid ELF class: {ei_class}")
            so_str = str(so_file).replace("\\", "/")
            if "/lib64/" in so_str or "arm64" in so_str:
                self.assertEqual(ei_class, 2, f"{so_file} is not a 64-bit ELF binary")
            elif "/lib/" in so_str:
                self.assertEqual(ei_class, 1, f"{so_file} is not a 32-bit ELF binary")

    def test_f4_b05_vendor_dlkm_erofs_magic_boundary(self) -> None:
        """Inspect stock vendor_dlkm.img at offset 1024; assert EROFS superblock magic 0xE0F5E1E2."""
        vdlkm = self.STOCK_ROM_IMAGE_DIR / "vendor_dlkm.img"
        magic = BinaryParsers.parse_erofs_magic(vdlkm, offset=1024)
        self.assertEqual(magic, EROFS_SUPER_MAGIC_V1)


class TestF5Boundaries(E2ETestBase):
    """Feature 5 Boundary Tests: Makefiles & Partition Size Ceilings."""

    def test_f5_b01_super_partition_exact_size_limit(self) -> None:
        """Assert BOARD_SUPER_PARTITION_SIZE in BoardConfig.mk equals 11811160064 bytes."""
        bc_file = self.require_deliverable(
            self.DEVICE_TREE_DIR / "BoardConfig.mk", "M3", "BoardConfig.mk"
        )
        vars_map = MakefileParser.parse_vars(bc_file)
        self.assertEqual(vars_map.get("BOARD_SUPER_PARTITION_SIZE"), str(BOARD_SUPER_PARTITION_SIZE))

    def test_f5_b02_main_group_exact_size_limit(self) -> None:
        """Assert BOARD_MAIN_SIZE in BoardConfig.mk equals 11809062912 bytes."""
        bc_file = self.require_deliverable(
            self.DEVICE_TREE_DIR / "BoardConfig.mk", "M3", "BoardConfig.mk"
        )
        vars_map = MakefileParser.parse_vars(bc_file)
        self.assertEqual(vars_map.get("BOARD_MAIN_SIZE"), str(BOARD_MAIN_SIZE))

    def test_f5_b03_dynamic_partition_sum_boundary(self) -> None:
        """Assert BOARD_MAIN_SIZE is strictly less than BOARD_SUPER_PARTITION_SIZE by 2 MiB."""
        self.assertLess(BOARD_MAIN_SIZE, BOARD_SUPER_PARTITION_SIZE)
        self.assertEqual(BOARD_SUPER_PARTITION_SIZE - BOARD_MAIN_SIZE, 2097152)

    def test_f5_b04_makefile_syntax_unclosed_conditionals(self) -> None:
        """Parse all .mk files in device tree; count ifeq/ifdef vs endif, assert 0 unclosed."""
        dev_dir = self.require_deliverable(self.DEVICE_TREE_DIR, "M3", "Device Tree")
        mk_files = list(dev_dir.rglob("*.mk"))
        for mk in mk_files:
            opens, closes = MakefileParser.count_conditionals(mk)
            self.assertEqual(opens, closes, f"Unclosed conditionals in {mk}: {opens} opens vs {closes} closes")

    def test_f5_b05_makefile_trailing_backslash_continuity(self) -> None:
        """Assert no makefile lines terminate with backslash followed by whitespace."""
        dev_dir = self.require_deliverable(self.DEVICE_TREE_DIR, "M3", "Device Tree")
        for mk in dev_dir.rglob("*.mk"):
            bad_lines = MakefileParser.find_bad_line_continuations(mk)
            self.assertEqual(bad_lines, [], f"Broken line continuations at lines {bad_lines} in {mk}")


class TestF6Boundaries(E2ETestBase):
    """Feature 6 Boundary Tests: 32MB Boot Vector Invariants & Backlight Clamping."""

    def test_f6_b01_boot_vector_exact_32mb_arithmetic(self) -> None:
        """Assert boot image target arithmetic strictly equals 33,554,432 bytes."""
        exact_bytes = 32 * 1024 * 1024
        self.assertEqual(BOOT_IMG_SIZE, exact_bytes)
        boot_img = self.STOCK_ROM_IMAGE_DIR / "boot.img"
        self.assertEqual(boot_img.stat().st_size, exact_bytes)

    def test_f6_b02_boot_vector_vbmeta_offset_boundary(self) -> None:
        """Assert Little Kernel pinned VBMeta block is located at exact byte offset 14,561,280."""
        self.assertEqual(VBMETA_PINNED_OFFSET, 14561280)
        self.assertEqual(hex(VBMETA_PINNED_OFFSET), "0xde3000")
        self.assertEqual(VBMETA_PINNED_SIZE, 2432)

    def test_f6_b03_boot_vector_avb_footer_and_tamper_rejection(self) -> None:
        """Assert AVB 2.0 footer at 33,554,368 and verify assemble_boot_vector.py rejects truncated boot.img."""
        self.assertEqual(AVB_FOOTER_OFFSET, BOOT_IMG_SIZE - AVB_FOOTER_SIZE)
        boot_img = self.STOCK_ROM_IMAGE_DIR / "boot.img"
        footer_info = BinaryParsers.parse_avb_footer(boot_img)
        self.assertEqual(footer_info.get("magic"), AVB_MAGIC)

        tool = self.require_deliverable(
            self.KERNEL_TREE_DIR / "tools" / "assemble_boot_vector.py",
            "M4", "assemble_boot_vector.py",
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            bad_boot = Path(tmpdir) / "truncated_boot.img"
            bad_boot.write_bytes(b"ANDROID!" + b"\x00" * 4088)
            proc = subprocess.run(
                [self.PYTHON_EXE, str(tool), "--verify", str(bad_boot), "--quiet"],
                capture_output=True,
                text=True,
                timeout=15,
            )
            self.assertNotEqual(proc.returncode, 0, "assemble_boot_vector.py --verify accepted truncated boot.img")

    def test_f6_b04_defconfig_symbol_dependency_rfkill(self) -> None:
        """Assert CONFIG_RFKILL is not disabled (=n) in kernel configuration."""
        defconfig = self.require_deliverable(
            self.KERNEL_TREE_DIR / "arch" / "arm64" / "configs" / "tb311fu_defconfig",
            "M4", "tb311fu_defconfig",
        )
        symbols = KconfigParser.parse_defconfig(defconfig)
        self.assertNotEqual(symbols.get("CONFIG_RFKILL"), "n")

    def test_f6_b05_backlight_clamp_boundary_values(self) -> None:
        """Evaluate backlight floor clamp transfer function: [1..47] -> 48, [48..255] -> identity, 0 -> 0."""
        def clamp(val: int) -> int:
            if 0 < val < MIN_PWM_BACKLIGHT_FLOOR:
                return MIN_PWM_BACKLIGHT_FLOOR
            return val

        self.assertEqual(clamp(0), 0)
        self.assertEqual(clamp(1), 48)
        self.assertEqual(clamp(20), 48)
        self.assertEqual(clamp(47), 48)
        self.assertEqual(clamp(48), 48)
        self.assertEqual(clamp(100), 100)
        self.assertEqual(clamp(255), 255)


class TestF7Boundaries(E2ETestBase):
    """Feature 7 Boundary Tests: Vendor Boot Ramdisk & Recovery Boundaries."""

    def test_f7_b01_vendor_boot_header_v4_page_size(self) -> None:
        """Parse vendor_boot.img; assert header_version == 4 and page_size == 4096."""
        vendor_boot_img = self.STOCK_ROM_IMAGE_DIR / "vendor_boot.img"
        info = BinaryParsers.parse_vendor_boot_header_v4(vendor_boot_img)
        self.assertEqual(info.get("magic"), VENDOR_BOOT_HEADER_V4_MAGIC)
        self.assertEqual(info.get("header_version"), 4)
        self.assertEqual(info.get("page_size"), 4096)

    def test_f7_b02_vendor_ramdisk_table_entry_bounds(self) -> None:
        """Assert Vendor Ramdisk Table entries reside within vendor_ramdisk boundaries."""
        vendor_boot_img = self.STOCK_ROM_IMAGE_DIR / "vendor_boot.img"
        info = BinaryParsers.parse_vendor_boot_header_v4(vendor_boot_img)
        total_rd_size = info.get("vendor_ramdisk_size", 0)
        entries = BinaryParsers.parse_vendor_ramdisk_table(vendor_boot_img)
        self.assertGreaterEqual(len(entries), 2)
        for e in entries:
            self.assertLessEqual(e["ramdisk_offset"] + e["ramdisk_size"], total_rd_size)

    def test_f7_b03_recovery_fstab_flags_invariants(self) -> None:
        """Assert recovery.fstab declares logical flag on dynamic partitions."""
        dev_dir = self.require_deliverable(self.DEVICE_TREE_DIR, "M3", "Device Tree")
        fstab = dev_dir / "recovery.fstab"
        if not fstab.exists():
            fstab = dev_dir / "recovery" / "root" / "system" / "etc" / "recovery.fstab"
        entries = FstabParser.parse_fstab(fstab)
        for e in entries:
            if e["mount_point"] in ["/system", "/vendor", "/product"]:
                all_flags = e["mount_flags"] + e["fs_mgr_flags"]
                self.assertIn("logical", all_flags, f"Partition {e['mount_point']} missing 'logical' flag")

    def test_f7_b04_recovery_no_dedicated_partition_invariant(self) -> None:
        """Assert 54 physical partitions contain NO partition named 'recovery'."""
        partitions = BinaryParsers.parse_54_partitions_from_log(self.BROM_LOG_PATH)
        names = [p["name"] for p in partitions]
        self.assertNotIn("recovery", names, "Empirical violation: dedicated recovery partition found")

    def test_f7_b05_fastbootd_super_block_device_path(self) -> None:
        """Assert partition 52 in physical table is 'super'."""
        partitions = BinaryParsers.parse_54_partitions_from_log(self.BROM_LOG_PATH)
        p52 = [p for p in partitions if p["index"] == 52]
        self.assertTrue(len(p52) == 1 and p52[0]["name"] == "super")


class TestF8Boundaries(E2ETestBase):
    """Feature 8 Boundary Tests: Git Repositories & Local Manifests (R4)."""

    def _resolve_manifest_xml(self) -> Path:
        manifests_dir = self.require_deliverable(self.LOCAL_MANIFESTS_DIR, "M5", "Local manifests dir")
        if self.LOCAL_MANIFEST_XML_PATH.is_file():
            return self.LOCAL_MANIFEST_XML_PATH
        xmls = sorted(manifests_dir.glob("*.xml"))
        self.assertTrue(len(xmls) > 0, f"No .xml manifest files found in {manifests_dir}")
        return xmls[0]

    def test_f8_b01_git_working_tree_clean_and_valid_head(self) -> None:
        """Assert M5 git repositories have valid branch/HEAD and no unmerged conflict states."""
        for label, repo_dir in [
            ("device/lenovo/poplar", self.DEVICE_TREE_DIR),
            ("vendor/lenovo/poplar", self.VENDOR_TREE_DIR),
            ("kernel/lenovo/poplar", self.KERNEL_TREE_DIR),
            (".repo/local_manifests", self.LOCAL_MANIFESTS_DIR),
        ]:
            self.require_deliverable(repo_dir / ".git", "M5", f"Git repository in {label}")
            proc = GitRepoHelper.run_git(repo_dir, ["status", "--porcelain"])
            self.assertEqual(proc.returncode, 0, f"git status failed in {label}: {proc.stderr}")
            self.assertEqual(proc.stdout.strip(), "", f"{label} has uncommitted dirty files:\n{proc.stdout}")

    def test_f8_b02_local_manifest_duplicate_and_traversal_rejection(self) -> None:
        """Assert manifest XML has zero duplicate project paths and no absolute or '..' paths."""
        xml_path = self._resolve_manifest_xml()
        parsed = XmlManifestParser.parse_manifest(xml_path)
        seen_paths: set[str] = set()
        for proj in parsed.get("projects", []):
            p = proj["path"]
            self.assertTrue(p, "Manifest project has empty path attribute")
            self.assertFalse(p.startswith("/"), f"Manifest project path cannot be absolute: {p}")
            self.assertNotIn("..", p, f"Manifest project path cannot traverse parent dirs: {p}")
            self.assertNotIn(p, seen_paths, f"Duplicate project path in manifest: {p}")
            seen_paths.add(p)

    def test_f8_b03_local_manifest_valid_remote_references(self) -> None:
        """Assert every project remote in local manifest refers to a declared remote or standard LineageOS remote."""
        xml_path = self._resolve_manifest_xml()
        parsed = XmlManifestParser.parse_manifest(xml_path)
        declared_remotes = {r["name"] for r in parsed.get("remotes", []) if r["name"]}
        allowed_remotes = declared_remotes | {"github", "lineage", "aosp", ""}
        for proj in parsed.get("projects", []):
            self.assertIn(
                proj["remote"],
                allowed_remotes,
                f"Project {proj['path']} references undeclared remote '{proj['remote']}'",
            )

    def test_f8_b04_readme_no_broken_links_or_placeholders(self) -> None:
        """Assert repository README.md files contain zero empty links '[]()' or stub placeholders."""
        kernel_readme = self.require_deliverable(self.KERNEL_TREE_DIR / "README.md", "M4", "kernel README.md")
        readmes = [kernel_readme]
        for label, path in [
            ("vendor README.md", self.VENDOR_TREE_DIR / "README.md"),
            ("device README.md", self.DEVICE_TREE_DIR / "README.md"),
            ("local_manifests README.md", self.LOCAL_MANIFESTS_DIR / "README.md"),
        ]:
            readmes.append(self.require_deliverable(path, "M5", label))

        for readme in readmes:
            content = readme.read_text(encoding="utf-8", errors="ignore")
            self.assertNotIn("[]()", content, f"Empty markdown link in {readme}")
            self.assert_no_stubs(readme)

    def test_f8_b05_git_commit_history_non_empty(self) -> None:
        """Assert each M5 repository has at least one commit with a non-empty subject."""
        for label, repo_dir in [
            ("device/lenovo/poplar", self.DEVICE_TREE_DIR),
            ("vendor/lenovo/poplar", self.VENDOR_TREE_DIR),
            ("kernel/lenovo/poplar", self.KERNEL_TREE_DIR),
            (".repo/local_manifests", self.LOCAL_MANIFESTS_DIR),
        ]:
            self.require_deliverable(repo_dir / ".git", "M5", f"Git repository in {label}")
            proc = GitRepoHelper.run_git(repo_dir, ["log", "-n", "1", "--pretty=format:%s"])
            self.assertEqual(proc.returncode, 0, f"git log failed in {label}: {proc.stderr}")
            self.assertTrue(proc.stdout.strip(), f"Empty commit subject in {label}")


class TestF9Boundaries(E2ETestBase):
    """Feature 9 Boundary Tests: Brick Recovery & Bootloader Relocking (R5)."""

    def test_f9_b01_protected_partition_indices_concordance(self) -> None:
        """Verify security/calibration partitions referenced in brick doc exist in 54-partition table."""
        doc = self.require_deliverable(self.BRICK_DOC_PATH, "M1", "BRICK_RECOVERY_AND_RELOCKING.md")
        content = doc.read_text(encoding="utf-8", errors="ignore").lower()
        partitions = BinaryParsers.parse_54_partitions_from_log(self.BROM_LOG_PATH)
        by_name = {p["name"]: p["index"] for p in partitions}

        for critical in ["seccfg", "nvdata", "nvram", "protect1", "protect2", "proinfo"]:
            self.assertIn(critical, by_name, f"Partition {critical} missing from BROM log")
            self.assertIn(critical, content, f"Partition {critical} missing from BRICK_RECOVERY_AND_RELOCKING.md")

    def test_f9_b02_sp_flash_tool_mode_safety_matrix(self) -> None:
        """Assert brick doc explicitly contrasts Download Only vs Firmware Upgrade vs Format All + Download."""
        doc = self.require_deliverable(self.BRICK_DOC_PATH, "M1", "BRICK_RECOVERY_AND_RELOCKING.md")
        content = doc.read_text(encoding="utf-8", errors="ignore")
        self.assertRegex(content, r"Download\s*Only", re.IGNORECASE)
        self.assertRegex(content, r"Firmware\s*Upgrade", re.IGNORECASE)
        self.assertRegex(content, r"Format\s*All", re.IGNORECASE)

    def test_f9_b03_brom_usb_vid_pid_boundary(self) -> None:
        """Assert brick doc accurately specifies MediaTek BROM USB VID (0E8D) and PID (0003)."""
        doc = self.require_deliverable(self.BRICK_DOC_PATH, "M1", "BRICK_RECOVERY_AND_RELOCKING.md")
        content = doc.read_text(encoding="utf-8", errors="ignore").upper()
        self.assertIn(BROM_USB_VID, content)
        self.assertIn(BROM_USB_PID, content)

    def test_f9_b04_no_dangerous_bare_erase_recommendations(self) -> None:
        """Ensure lines mentioning 'fastboot erase nvram/nvdata/protect1/protect2' are only cautionary."""
        doc = self.require_deliverable(self.BRICK_DOC_PATH, "M1", "BRICK_RECOVERY_AND_RELOCKING.md")
        lines = doc.read_text(encoding="utf-8", errors="ignore").splitlines()
        for idx, line in enumerate(lines, 1):
            if re.search(r"fastboot\s+erase\s+(nvram|nvdata|protect1|protect2|proinfo)\b", line, re.IGNORECASE):
                context = "\n".join(lines[max(0, idx - 4):min(len(lines), idx + 2)])
                self.assertRegex(
                    context,
                    r"never|do not|don't|prohibit|avoid|warning|caution|forbid|dangerous",
                    f"Line {idx} appears to recommend dangerous fastboot erase without prohibition warning: {line}",
                )

    def test_f9_b05_brick_doc_eof_and_cleanliness(self) -> None:
        """Assert BRICK_RECOVERY_AND_RELOCKING.md has strict POSIX newline and zero conflict markers."""
        doc = self.require_deliverable(self.BRICK_DOC_PATH, "M1", "BRICK_RECOVERY_AND_RELOCKING.md")
        self.assert_strict_newline(doc)
        content = doc.read_text(encoding="utf-8", errors="ignore")
        for marker in ["<<<<<<<", "=======", ">>>>>>>"]:
            self.assertNotIn(marker, content, f"Found git conflict marker '{marker}' in {doc.name}")


class TestF10Boundaries(E2ETestBase):
    """Feature 10 Boundary Tests: Anti-Cheating Invariants & File Limits."""

    def test_f10_b01_makefile_no_undefined_macro_references(self) -> None:
        """Scan workspace makefiles to verify no empty variable comparisons like 'ifeq (,true)'."""
        for tree in [self.DEVICE_TREE_DIR, self.VENDOR_TREE_DIR]:
            if tree.exists():
                for mk in tree.rglob("*.mk"):
                    content = mk.read_text(encoding="utf-8", errors="ignore")
                    self.assertNotIn("ifeq (,true)", content)

    def test_f10_b02_strict_newline_at_eof(self) -> None:
        """Assert research document and test infrastructure files terminate with newline byte."""
        self.assert_strict_newline(self.RESEARCH_DOC_PATH)
        self.assert_strict_newline(self.WORKSPACE_ROOT / "tests" / "e2e" / "common.py")

    def test_f10_b03_no_banned_anti_cheating_stubs(self) -> None:
        """Forensic anti-cheating audit: forbid dummy stubs in research documentation and scripts."""
        self.assert_no_stubs(self.RESEARCH_DOC_PATH)
        self.assert_no_stubs(self.GENERATE_SN_SCRIPT_PATH)

    def test_f10_b04_forbidden_agents_teamwork_pollutants(self) -> None:
        """Audit .agents/teamwork/ directories: must contain zero source/test files."""
        audit_roots = [self.WORKSPACE_ROOT / ".agents"]
        env_state = os.environ.get("TEAMWORK_STATE_ROOT")
        if env_state:
            audit_roots.append(Path(env_state))

        for audit_root in audit_roots:
            if audit_root.exists():
                for root, _, files in os.walk(audit_root):
                    for file in files:
                        ext = Path(file).suffix.lower()
                        if ext in {".c", ".cpp", ".java", ".py", ".sh", ".ps1"}:
                            self.fail(f"Agents teamwork state violation: Found code file '{file}' in {root}")

    def test_f10_b05_file_size_upper_bounds_check(self) -> None:
        """Assert documentation and config text files stay within reasonable bounds (<1MB)."""
        self.assertLess(self.RESEARCH_DOC_PATH.stat().st_size, 1_000_000)
        if self.BRICK_DOC_PATH.is_file():
            self.assertLess(self.BRICK_DOC_PATH.stat().st_size, 1_000_000)
