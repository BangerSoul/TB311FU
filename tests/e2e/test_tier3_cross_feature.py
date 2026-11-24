"""Tier 3: Cross-Feature Combinations (Pairwise Integration) Test Suite.
Validates 10 pairwise interface contracts across device, vendor, kernel, recovery,
stock firmware, git/local manifests, and brick/relocking specifications.
"""

from __future__ import annotations

from pathlib import Path
import re
import unittest

from tests.e2e.common import (
    BOARD_MAIN_SIZE,
    BOARD_SUPER_PARTITION_SIZE,
    MIN_PWM_BACKLIGHT_FLOOR,
    BinaryParsers,
    E2ETestBase,
    FstabParser,
    KconfigParser,
    MakefileParser,
    XmlManifestParser,
)


class TestTier3CrossFeatureCombinations(E2ETestBase):
    """Pairwise cross-feature integration test suite."""

    def test_f_pair_01_device_mk_and_vendor_blobs(self) -> None:
        """P01 (F5 Device Tree <-> F4 Vendor Tree): Verify device.mk inherits poplar-vendor.mk."""
        dev_mk = self.require_deliverable(
            self.DEVICE_TREE_DIR / "device.mk", "M3", "device.mk"
        )
        content = dev_mk.read_text(encoding="utf-8")
        self.assertIn(
            "vendor/lenovo/poplar/poplar-vendor.mk", content,
            "device.mk must inherit vendor/lenovo/poplar/poplar-vendor.mk",
        )

    def test_f_pair_02_boardconfig_and_vendor_boardconfig(self) -> None:
        """P02 (F5 Device Tree <-> F4 Vendor Tree): BoardConfig includes BoardConfigVendor.mk."""
        bc_file = self.require_deliverable(
            self.DEVICE_TREE_DIR / "BoardConfig.mk", "M3", "BoardConfig.mk"
        )
        content = bc_file.read_text(encoding="utf-8")
        self.assertTrue(
            re.search(r"include.*vendor/lenovo/poplar/BoardConfigVendor\.mk", content),
            "BoardConfig.mk must include vendor/lenovo/poplar/BoardConfigVendor.mk",
        )

    def test_f_pair_03_boardconfig_and_kernel_defconfig(self) -> None:
        """P03 (F5 Device Tree <-> F6 Kernel Tree): Architecture flags match kernel defconfig."""
        bc_file = self.require_deliverable(
            self.DEVICE_TREE_DIR / "BoardConfig.mk", "M3", "BoardConfig.mk"
        )
        defconfig = self.require_deliverable(
            self.KERNEL_TREE_DIR / "arch" / "arm64" / "configs" / "tb311fu_defconfig",
            "M4", "tb311fu_defconfig",
        )
        bc_vars = MakefileParser.parse_vars(bc_file)
        k_symbols = KconfigParser.parse_defconfig(defconfig)

        if bc_vars.get("TARGET_ARCH") == "arm64":
            self.assertEqual(k_symbols.get("CONFIG_ARM64"), "y")
        if bc_vars.get("BOARD_KERNEL_PAGESIZE") == "4096":
            self.assertEqual(k_symbols.get("CONFIG_ARM64_4K_PAGES"), "y")
        self.assertEqual(bc_vars.get("TARGET_KERNEL_CONFIG"), "tb311fu_defconfig")

    def test_f_pair_04_boardconfig_and_recovery_vendor_boot(self) -> None:
        """P04 (F5 Device Tree <-> F7 Recovery): BoardConfig specifies embedded recovery in vendor_boot."""
        bc_file = self.require_deliverable(
            self.DEVICE_TREE_DIR / "BoardConfig.mk", "M3", "BoardConfig.mk"
        )
        bc_vars = MakefileParser.parse_vars(bc_file)
        self.assertEqual(
            bc_vars.get("BOARD_MOVE_RECOVERY_RESOURCES_TO_VENDOR_BOOT"), "true",
            "BOARD_MOVE_RECOVERY_RESOURCES_TO_VENDOR_BOOT must be true",
        )
        self.assertEqual(
            bc_vars.get("TARGET_NO_RECOVERY"), "true",
            "TARGET_NO_RECOVERY must be true for embedded vendor_boot recovery",
        )

    def test_f_pair_05_boardconfig_super_and_device_fstab(self) -> None:
        """P05 (F5 Device Tree <-> F1/F2 Stock Super): Validate super geometry across stock image & docs."""
        super_empty = self.STOCK_ROM_IMAGE_DIR / "super_empty.img"
        lp_info = BinaryParsers.parse_lp_metadata(super_empty)
        self.assertEqual(lp_info.get("geometry_magic"), 0x616c4467)

        content = self.RESEARCH_DOC_PATH.read_text(encoding="utf-8")
        self.assertTrue(
            str(BOARD_SUPER_PARTITION_SIZE) in content or f"{BOARD_SUPER_PARTITION_SIZE:,}" in content,
            f"Expected super size {BOARD_SUPER_PARTITION_SIZE} not documented in research doc",
        )
        self.assertTrue(
            str(BOARD_MAIN_SIZE) in content or f"{BOARD_MAIN_SIZE:,}" in content,
            f"Expected main group size {BOARD_MAIN_SIZE} not documented in research doc",
        )

        if (self.DEVICE_TREE_DIR / "BoardConfig.mk").is_file():
            bc_vars = MakefileParser.parse_vars(self.DEVICE_TREE_DIR / "BoardConfig.mk")
            self.assertEqual(bc_vars.get("BOARD_SUPER_PARTITION_SIZE"), str(BOARD_SUPER_PARTITION_SIZE))
            self.assertEqual(bc_vars.get("BOARD_MAIN_SIZE"), str(BOARD_MAIN_SIZE))

    def test_f_pair_06_kernel_backlight_patch_and_device_overlay(self) -> None:
        """P06 (F6 Kernel Tree <-> F2/F5 Platform Quirk): Backlight clamp matches quirk solution."""
        content = self.RESEARCH_DOC_PATH.read_text(encoding="utf-8")
        self.assertIn(str(MIN_PWM_BACKLIGHT_FLOOR), content)
        self.assertIn("pwm_bl.c", content)

        patch_path = self.KERNEL_TREE_DIR / "patches" / "0001-backlight-floor-clamp-48.patch"
        self.require_deliverable(patch_path, "M4", "Backlight floor clamp patch")
        patch_content = patch_path.read_text(encoding="utf-8")
        self.assertIn(str(MIN_PWM_BACKLIGHT_FLOOR), patch_content)
        self.assertIn("pwm_bl.c", patch_content)

    def test_f_pair_07_proprietary_files_and_stock_rom_maps(self) -> None:
        """P07 (F4 Vendor Tree <-> F1 Stock ROM): Proprietary files correlate with stock ROM."""
        prop_files = self.require_deliverable(
            self.VENDOR_TREE_DIR / "proprietary-files.txt", "M2", "Proprietary files list"
        )
        content = prop_files.read_text(encoding="utf-8")
        self.assertIn("hwcomposer.mt6768.so", content)
        self.assertIn("libGLES_mali.so", content)
        self.assertIn("wlan_drv_gen4m_6768.ko", content)

    def test_f_pair_08_scatter_table_and_recovery_fstab_mounts(self) -> None:
        """P08 (F1/F2 Scatter 54 Partitions <-> F7 Recovery): Recovery fstab points to valid partitions."""
        partitions = BinaryParsers.parse_54_partitions_from_log(self.BROM_LOG_PATH)
        partition_names = {p["name"] for p in partitions}

        required_physical = {"misc", "super", "userdata"}
        for p in required_physical:
            self.assertIn(p, partition_names, f"Physical partition '{p}' missing from scatter")

        dev_dir = self.DEVICE_TREE_DIR
        fstab = dev_dir / "recovery.fstab"
        if not fstab.exists():
            fstab = dev_dir / "recovery" / "root" / "system" / "etc" / "recovery.fstab"
        if fstab.is_file():
            entries = FstabParser.parse_fstab(fstab)
            for e in entries:
                src = e["source"]
                if src.startswith("/dev/block/by-name/"):
                    bname = src.replace("/dev/block/by-name/", "")
                    if "slotselect" in e["fs_mgr_flags"]:
                        self.assertIn(f"{bname}_a", partition_names, f"slotselect fstab block '{bname}_a' not in physical partition map")
                        self.assertIn(f"{bname}_b", partition_names, f"slotselect fstab block '{bname}_b' not in physical partition map")
                    elif bname not in ["boot", "system", "vendor", "product", "system_ext"]:
                        self.assertIn(bname, partition_names, f"fstab block device '{bname}' not in physical partition map")

    def test_f_pair_09_local_manifests_and_tree_paths(self) -> None:
        """P09 (F8 Local Manifests <-> F4/F5/F6 Trees): Manifest XML paths align with workspace trees."""
        manifests_dir = self.require_deliverable(self.LOCAL_MANIFESTS_DIR, "M5", "Local manifests dir")
        xml_path = self.LOCAL_MANIFEST_XML_PATH if self.LOCAL_MANIFEST_XML_PATH.is_file() else sorted(manifests_dir.glob("*.xml"))[0]
        parsed = XmlManifestParser.parse_manifest(xml_path)
        manifest_paths = {p["path"] for p in parsed.get("projects", [])}

        for rel_tree in ["device/lenovo/poplar", "vendor/lenovo/poplar", "kernel/lenovo/poplar"]:
            self.assertIn(rel_tree, manifest_paths, f"'{rel_tree}' missing from local manifest")
            self.assertTrue(
                (self.WORKSPACE_ROOT / rel_tree).is_dir(),
                f"Manifest references '{rel_tree}' which does not exist on disk",
            )

    def test_f_pair_10_brick_relocking_and_unlock_seccfg_consistency(self) -> None:
        """P10 (F9 Brick/Relocking <-> F2 Unlock/54-Partition Map): Consistent seccfg and BROM details."""
        brick_doc = self.require_deliverable(self.BRICK_DOC_PATH, "M1", "BRICK_RECOVERY_AND_RELOCKING.md")
        brick_text = brick_doc.read_text(encoding="utf-8", errors="ignore").lower()
        research_text = self.RESEARCH_DOC_PATH.read_text(encoding="utf-8", errors="ignore").lower()

        for shared_term in ["seccfg", "nvram", "nvdata", "mtkclient", "sn.img"]:
            self.assertIn(shared_term, research_text, f"Term '{shared_term}' missing from research doc")
            self.assertIn(shared_term, brick_text, f"Term '{shared_term}' missing from brick recovery doc")
