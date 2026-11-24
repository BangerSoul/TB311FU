"""Tier 1: Feature Coverage (Category-Partition Happy Path) Test Suite.
Validates 10 core feature groups covering all 17 features in PROJECT.md Feature Inventory
and Requirements R1-R5 in ORIGINAL_REQUEST.md, with 5 tests per feature (50 tests total).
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
    AVB_MAGIC,
    BOARD_PLATFORM,
    BOOT_IMG_SHA256,
    BOOT_IMG_SIZE,
    BUILD_PROP_SHA256,
    DEVICE_CODENAME,
    DEVICE_MODEL,
    DEVICE_PRODUCT_MODEL,
    DTBO_IMG_SHA256,
    DTBO_IMG_SIZE,
    E2ETestBase,
    EROFS_SUPER_MAGIC_V1,
    FstabParser,
    GitRepoHelper,
    INIT_BOOT_IMG_SHA256,
    INIT_BOOT_IMG_SIZE,
    KconfigParser,
    LP_METADATA_GEOMETRY_MAGIC,
    LP_METADATA_HEADER_MAGIC,
    MakefileParser,
    PropParser,
    SN_IMG_HEADER_MAGIC,
    SN_IMG_PADDING_LENGTH,
    SN_IMG_PADDING_OFFSET,
    SN_IMG_SERIAL_OFFSET,
    SN_IMG_SIZE,
    SUPER_EMPTY_IMG_SHA256,
    SUPER_EMPTY_IMG_SIZE,
    SUPER_IMG_SHA256,
    SUPER_IMG_SIZE,
    TOTAL_PHYSICAL_PARTITIONS,
    VBMETA_PINNED_OFFSET,
    VENDOR_BOOT_IMG_SHA256,
    VENDOR_BOOT_IMG_SIZE,
    BinaryParsers,
    XmlManifestParser,
)


class TestF1StockRom(E2ETestBase):
    """Feature 1: Stock ROM Discovery, Hashes & Dynamic Super Geometry."""

    def test_f1_01_stock_rom_directory_structure(self) -> None:
        """Verify existence of official stock ROM directory and image subfolder."""
        self.assertTrue(
            self.STOCK_ROM_DIR.exists(),
            f"Stock ROM folder missing: {self.STOCK_ROM_DIR}",
        )
        self.assertTrue(
            self.STOCK_ROM_IMAGE_DIR.exists(),
            f"Stock ROM image folder missing: {self.STOCK_ROM_IMAGE_DIR}",
        )
        images = list(self.STOCK_ROM_IMAGE_DIR.glob("*"))
        self.assertGreaterEqual(
            len(images), 40,
            f"Stock ROM image folder expected >= 40 image files, found {len(images)}",
        )

    def test_f1_02_sp_flash_tool_distribution_files(self) -> None:
        """Verify SP Flash Tool executable, library, download agent, auth, and command files."""
        flash_tool_exe = self.STOCK_ROM_DIR / "flash_tool.exe"
        flash_tool_lib = self.STOCK_ROM_DIR / "FlashToolLib.dll"
        da_bin = self.STOCK_ROM_DIR / "MTK_AllInOne_DA.bin"
        auth_file = self.STOCK_ROM_DIR / "auth_sv5.auth"
        rescue_cmd = self.STOCK_ROM_DIR / "Rescue.cmd"

        self.assertTrue(flash_tool_exe.is_file(), f"flash_tool.exe missing at {flash_tool_exe}")
        self.assertGreater(flash_tool_exe.stat().st_size, 10_000_000, "flash_tool.exe size < 10MB")

        self.assertTrue(flash_tool_lib.is_file(), f"FlashToolLib.dll missing at {flash_tool_lib}")
        self.assertGreater(flash_tool_lib.stat().st_size, 1_000_000, "FlashToolLib.dll size < 1MB")

        self.assertTrue(da_bin.is_file(), f"MTK_AllInOne_DA.bin missing at {da_bin}")
        self.assertEqual(da_bin.stat().st_size, 634880, "MTK_AllInOne_DA.bin size != 634,880 B")

        self.assertTrue(auth_file.is_file(), f"auth_sv5.auth missing at {auth_file}")
        self.assertEqual(auth_file.stat().st_size, 2272, "auth_sv5.auth size != 2,272 B")

        self.assertTrue(rescue_cmd.is_file(), f"Rescue.cmd missing at {rescue_cmd}")

    def test_f1_03_core_boot_images_hash_verification(self) -> None:
        """Verify byte sizes and cryptographic SHA256 hashes of boot, vendor_boot, init_boot."""
        boot_img = self.STOCK_ROM_IMAGE_DIR / "boot.img"
        vendor_boot_img = self.STOCK_ROM_IMAGE_DIR / "vendor_boot.img"
        init_boot_img = self.STOCK_ROM_IMAGE_DIR / "init_boot.img"

        self.assertEqual(boot_img.stat().st_size, BOOT_IMG_SIZE)
        self.assertEqual(self.compute_sha256(boot_img), BOOT_IMG_SHA256)

        self.assertEqual(vendor_boot_img.stat().st_size, VENDOR_BOOT_IMG_SIZE)
        self.assertEqual(self.compute_sha256(vendor_boot_img), VENDOR_BOOT_IMG_SHA256)

        self.assertEqual(init_boot_img.stat().st_size, INIT_BOOT_IMG_SIZE)
        self.assertEqual(self.compute_sha256(init_boot_img), INIT_BOOT_IMG_SHA256)

    def test_f1_04_system_metadata_and_super_images(self) -> None:
        """Verify sizes, SHA256 hashes, liblp super geometry, and EROFS filesystem magic."""
        super_img = self.STOCK_ROM_IMAGE_DIR / "super.img"
        super_empty_img = self.STOCK_ROM_IMAGE_DIR / "super_empty.img"
        dtbo_img = self.STOCK_ROM_IMAGE_DIR / "dtbo.img"

        self.assertEqual(super_img.stat().st_size, SUPER_IMG_SIZE)
        self.assertEqual(self.compute_sha256(super_img), SUPER_IMG_SHA256)

        self.assertEqual(super_empty_img.stat().st_size, SUPER_EMPTY_IMG_SIZE)
        self.assertEqual(self.compute_sha256(super_empty_img), SUPER_EMPTY_IMG_SHA256)

        lp_info = BinaryParsers.parse_lp_metadata(super_empty_img)
        self.assertEqual(lp_info.get("geometry_magic"), LP_METADATA_GEOMETRY_MAGIC)
        self.assertEqual(lp_info.get("header_magic"), LP_METADATA_HEADER_MAGIC)
        self.assertEqual(lp_info.get("partitions_num"), 14)

        self.assertEqual(dtbo_img.stat().st_size, DTBO_IMG_SIZE)
        self.assertEqual(self.compute_sha256(dtbo_img), DTBO_IMG_SHA256)

        for dlkm_name in ["vendor_dlkm.img", "system_dlkm.img", "odm_dlkm.img"]:
            dlkm_path = self.STOCK_ROM_IMAGE_DIR / dlkm_name
            self.assertEqual(
                BinaryParsers.parse_erofs_magic(dlkm_path, offset=1024),
                EROFS_SUPER_MAGIC_V1,
                f"{dlkm_name} missing EROFS superblock magic",
            )

    def test_f1_05_stock_build_prop_fingerprint(self) -> None:
        """Parse stock build.prop and assert device fingerprint properties."""
        prop_file = self.STOCK_ROM_IMAGE_DIR / "build.prop"
        self.assertTrue(prop_file.is_file(), f"build.prop missing at {prop_file}")
        self.assertEqual(self.compute_sha256(prop_file), BUILD_PROP_SHA256)

        props = PropParser.parse_properties(prop_file)
        self.assertEqual(props.get("ro.product.system.device"), DEVICE_MODEL)
        self.assertEqual(props.get("ro.product.system.model"), DEVICE_PRODUCT_MODEL)
        self.assertEqual(props.get("ro.system.build.version.release"), "16")
        self.assertEqual(props.get("ro.system.build.version.sdk"), "36")


class TestF2TechDocs(E2ETestBase):
    """Feature 2: Technical Research, SoC, 54-Partition Map & Unlock Token."""

    def test_f2_01_documentation_file_presence(self) -> None:
        """Assert TB311FU_TECHNICAL_RESEARCH.md exists, >30KB, with 8 numbered sections."""
        self.assertTrue(
            self.RESEARCH_DOC_PATH.is_file(),
            f"Documentation file missing: {self.RESEARCH_DOC_PATH}",
        )
        doc_size = self.RESEARCH_DOC_PATH.stat().st_size
        self.assertGreater(doc_size, 30_000, f"Doc size {doc_size} is less than 30,000 bytes")

        content = self.RESEARCH_DOC_PATH.read_text(encoding="utf-8", errors="ignore")
        sections = re.findall(r"^##\s+(\d+)\.\s+", content, re.MULTILINE)
        section_nums = [int(s) for s in sections]
        for expected_num in range(1, 9):
            self.assertIn(
                expected_num, section_nums,
                f"Missing numbered section {expected_num} in research document",
            )

    def test_f2_02_soc_and_hardware_specifications(self) -> None:
        """Assert document specifies MT8786, Helio G85, Cortex-A75/A55, Mali-G52, arm64-v8a, GKI 6.6."""
        content = self.RESEARCH_DOC_PATH.read_text(encoding="utf-8", errors="ignore")
        self.assertIn("MT8786", content)
        self.assertIn("Helio G85", content)
        self.assertIn("Cortex-A75", content)
        self.assertIn("Cortex-A55", content)
        self.assertIn("Mali-G52", content)
        self.assertIn("arm64-v8a", content)
        self.assertIn("6.6.82", content)
        self.assertTrue(re.search(r"binder", content, re.IGNORECASE))

    def test_f2_03_physical_54_partition_map(self) -> None:
        """Parse 54-partition physical layout table, verifying all 54 partitions from index 0 to 53."""
        partitions = BinaryParsers.parse_54_partitions_from_doc(self.RESEARCH_DOC_PATH)
        self.assertEqual(
            len(partitions), TOTAL_PHYSICAL_PARTITIONS,
            f"Expected {TOTAL_PHYSICAL_PARTITIONS} partitions in table, parsed {len(partitions)}",
        )
        self.assertEqual(partitions[0]["index"], 0)
        self.assertEqual(partitions[0]["name"], "preloader")
        self.assertEqual(partitions[53]["index"], 53)
        self.assertEqual(partitions[53]["name"], "userdata")

    def test_f2_04_bootloader_unlocking_procedures(self) -> None:
        """Assert docs & guide detail Method A (LK 356-byte sn.img) and Method B (mtkclient BROM)."""
        content = self.RESEARCH_DOC_PATH.read_text(encoding="utf-8", errors="ignore")
        self.assertIn("356", content)
        self.assertIn("1a2blenovo3c4d5e", content)
        self.assertIn("sn.img", content)
        self.assertTrue(re.search(r"mtkclient\b", content, re.IGNORECASE))
        self.assertTrue(re.search(r"seccfg\b", content, re.IGNORECASE))

        self.assertTrue(self.UNLOCK_GUIDE_PATH.is_file(), f"Missing {self.UNLOCK_GUIDE_PATH}")
        guide_text = self.UNLOCK_GUIDE_PATH.read_text(encoding="utf-8", errors="ignore")
        self.assertIn("Bootloader_SN_Part1", guide_text)
        self.assertIn("Bootloader_SN_Part2", guide_text)
        self.assertIn("fastboot oem unlock", guide_text)

    def test_f2_05_flashing_workflows_and_token_generator_execution(self) -> None:
        """Assert flashing domains and execute generate_sn_token.py to verify 356-byte token output."""
        content = self.RESEARCH_DOC_PATH.read_text(encoding="utf-8", errors="ignore")
        self.assertTrue(re.search(r"fastbootd\b", content, re.IGNORECASE))
        self.assertTrue(re.search(r"SP Flash Tool\b", content, re.IGNORECASE))
        self.assertTrue(re.search(r"super\.img\b", content, re.IGNORECASE))

        self.assertTrue(self.GENERATE_SN_SCRIPT_PATH.is_file(), f"Missing {self.GENERATE_SN_SCRIPT_PATH}")
        p1 = "0123456789abcdef0123456789abcdef"
        p2 = "fedcba9876543210fedcba9876543210"
        with tempfile.TemporaryDirectory() as tmpdir:
            out_token = Path(tmpdir) / "test_sn.img"
            proc = subprocess.run(
                [self.PYTHON_EXE, str(self.GENERATE_SN_SCRIPT_PATH), p1, p2, str(out_token)],
                capture_output=True,
                text=True,
                timeout=15,
            )
            self.assertEqual(proc.returncode, 0, f"generate_sn_token.py failed: {proc.stderr}")
            self.assertTrue(out_token.is_file())
            raw = out_token.read_bytes()
            self.assertEqual(len(raw), SN_IMG_SIZE)
            self.assertEqual(raw[:len(SN_IMG_HEADER_MAGIC)], SN_IMG_HEADER_MAGIC)
            self.assertEqual(raw[SN_IMG_SERIAL_OFFSET:SN_IMG_PADDING_OFFSET], (p1 + p2).encode("ascii"))
            self.assertEqual(raw[SN_IMG_PADDING_OFFSET:], b"\x00" * SN_IMG_PADDING_LENGTH)


class TestF3SiblingDevices(E2ETestBase):
    """Feature 3: Sibling Device Mapping."""

    def test_f3_01_redmi_9_lancelot_lineageos_mapping(self) -> None:
        """Assert research doc references Xiaomi Redmi 9 (lancelot/galahad, MT6768)."""
        content = self.RESEARCH_DOC_PATH.read_text(encoding="utf-8", errors="ignore")
        self.assertTrue(re.search(r"lancelot\b", content, re.IGNORECASE))
        self.assertTrue(re.search(r"Redmi 9\b", content, re.IGNORECASE))
        self.assertIn("android_device_xiaomi_lancelot", content)

    def test_f3_02_lenovo_tb330fu_barley_mapping(self) -> None:
        """Assert research doc references Lenovo Tab M11 (TB330FU / barley)."""
        content = self.RESEARCH_DOC_PATH.read_text(encoding="utf-8", errors="ignore")
        self.assertIn("TB330FU", content)
        self.assertTrue(re.search(r"barley\b", content, re.IGNORECASE))

    def test_f3_03_lenovo_tb125fu_and_tb310fu_mapping(self) -> None:
        """Assert research doc references Lenovo Tab M10 Plus (TB125FU) and Tab M9 (TB310FU/tc422)."""
        content = self.RESEARCH_DOC_PATH.read_text(encoding="utf-8", errors="ignore")
        self.assertIn("TB125FU", content)
        self.assertIn("TB310FU", content)
        self.assertIn("tc422", content)

    def test_f3_04_verified_github_ecosystem_references(self) -> None:
        """Assert research doc includes links to verified community repositories."""
        content = self.RESEARCH_DOC_PATH.read_text(encoding="utf-8", errors="ignore")
        self.assertIn("kernel_lenovo_TB311FU", content)
        self.assertIn("ArrowOS_TB311FU", content)
        self.assertIn("lenovo-tb311fu-twrp-vendor_boot", content)
        self.assertIn("linux-lenovo-tb311fu", content)

    def test_f3_05_lenovo_official_gpl_kernel_source_link(self) -> None:
        """Assert presence of official Lenovo Open Source GPL tarball URL."""
        content = self.RESEARCH_DOC_PATH.read_text(encoding="utf-8", errors="ignore")
        self.assertIn(
            "https://download.lenovo.com/consumer/mobiles/lenovo_tab_(tb311fu)_opensource_zui_16.0.10.033_stable_version.tgz",
            content,
        )


class TestF4VendorExtraction(E2ETestBase):
    """Feature 4: Stock ROM Unpack & Vendor Blob Extraction."""

    def test_f4_01_vendor_tree_directory_structure(self) -> None:
        """Verify vendor/lenovo/poplar contains makefiles and proprietary-files.txt."""
        vendor_dir = self.require_deliverable(self.VENDOR_TREE_DIR, "M2", "Vendor Tree")
        self.assertTrue(vendor_dir.is_dir(), f"{vendor_dir} is not a directory")
        prop_files = self.require_deliverable(vendor_dir / "proprietary-files.txt", "M2", "proprietary-files.txt")
        bc_vendor = self.require_deliverable(vendor_dir / "BoardConfigVendor.mk", "M2", "BoardConfigVendor.mk")
        poplar_vendor = self.require_deliverable(vendor_dir / "poplar-vendor.mk", "M2", "poplar-vendor.mk")
        android_mk = self.require_deliverable(vendor_dir / "Android.mk", "M2", "Android.mk")
        self.assertTrue(prop_files.is_file())
        self.assertTrue(bc_vendor.is_file())
        self.assertTrue(poplar_vendor.is_file())
        self.assertTrue(android_mk.is_file())

    def test_f4_02_proprietary_files_format_and_count(self) -> None:
        """Parse proprietary-files.txt, asserting >= 150 entries and subsystem headers."""
        prop_files = self.require_deliverable(
            self.VENDOR_TREE_DIR / "proprietary-files.txt", "M2", "Proprietary files list"
        )
        lines = [line.strip() for line in prop_files.read_text(encoding="utf-8").splitlines()]
        entries = [l for l in lines if l and not l.startswith("#")]
        self.assertGreaterEqual(len(entries), 150, f"Expected >= 150 proprietary blobs, found {len(entries)}")

        content = prop_files.read_text(encoding="utf-8")
        for section in ["Audio", "Graphics", "Camera", "Connectivity"]:
            self.assertTrue(
                re.search(rf"#.*{section}", content, re.IGNORECASE),
                f"Missing {section} subsystem section in proprietary-files.txt",
            )

    def test_f4_03_essential_hal_blobs_coverage(self) -> None:
        """Assert proprietary-files.txt contains essential HAL libraries."""
        prop_files = self.require_deliverable(
            self.VENDOR_TREE_DIR / "proprietary-files.txt", "M2", "Proprietary files list"
        )
        content = prop_files.read_text(encoding="utf-8")
        essential_blobs = [
            "hwcomposer.mt6768.so",
            "libGLES_mali.so",
            "audio.primary.mt6768.so",
        ]
        for blob in essential_blobs:
            self.assertIn(blob, content, f"Essential HAL blob '{blob}' not found in proprietary list")

        bt_found = (
            "android.hardware.bluetooth-service-mediatek" in content
            or "android.hardware.bluetooth@1.0-impl-mediatek.so" in content
            or "libbluetooth_mtk.so" in content
        )
        self.assertTrue(bt_found, "MediaTek Bluetooth HAL service or library not found in proprietary list")

    def test_f4_04_vendor_dlkm_and_kernel_modules(self) -> None:
        """Assert out-of-tree Wi-Fi kernel driver wlan_drv_gen4m_6768.ko is listed and staged."""
        prop_files = self.require_deliverable(
            self.VENDOR_TREE_DIR / "proprietary-files.txt", "M2", "Proprietary files list"
        )
        content = prop_files.read_text(encoding="utf-8")
        self.assertIn("wlan_drv_gen4m_6768.ko", content)
        staged_ko = self.VENDOR_TREE_DIR / "proprietary" / "vendor_dlkm" / "lib" / "modules" / "wlan_drv_gen4m_6768.ko"
        self.assertTrue(staged_ko.is_file(), f"Staged Wi-Fi kernel module missing: {staged_ko}")
        self.assertGreater(staged_ko.stat().st_size, 100_000)

    def test_f4_05_blob_extraction_script_executability(self) -> None:
        """Verify extract-files.sh and setup-makefiles.sh exist and reference proprietary-files.txt."""
        extract_sh = self.DEVICE_TREE_DIR / "extract-files.sh"
        if not extract_sh.exists():
            extract_sh = self.VENDOR_TREE_DIR / "extract-files.sh"
        self.require_deliverable(extract_sh, "M2", "Blob extraction script extract-files.sh")
        content = extract_sh.read_text(encoding="utf-8", errors="ignore")
        self.assertIn("proprietary-files.txt", content)
        self.assertTrue(
            content.startswith("#!/bin/bash")
            or content.startswith("#!/usr/bin/env bash")
            or content.startswith("#!/bin/sh")
        )
        setup_sh = self.VENDOR_TREE_DIR / "setup-makefiles.sh"
        self.assertTrue(setup_sh.is_file(), f"Missing {setup_sh}")


class TestF5DeviceTree(E2ETestBase):
    """Feature 5: LineageOS Device Tree."""

    def test_f5_01_device_tree_directory_structure(self) -> None:
        """Verify device/lenovo/poplar contains essential core makefiles."""
        dev_dir = self.require_deliverable(self.DEVICE_TREE_DIR, "M3", "Device Tree")
        expected_files = [
            "AndroidProducts.mk",
            "BoardConfig.mk",
            "device.mk",
            "lineage_poplar.mk",
        ]
        for fname in expected_files:
            target = self.require_deliverable(dev_dir / fname, "M3", fname)
            self.assertTrue(target.is_file(), f"Missing required device tree file: {target}")

    def test_f5_02_androidproducts_mk_definitions(self) -> None:
        """Assert AndroidProducts.mk defines COMMON_LUNCH_CHOICES for lineage_poplar."""
        mk_file = self.require_deliverable(
            self.DEVICE_TREE_DIR / "AndroidProducts.mk", "M3", "AndroidProducts.mk"
        )
        variables = MakefileParser.parse_vars(mk_file)
        lunch = variables.get("COMMON_LUNCH_CHOICES", "")
        self.assertIn("lineage_poplar-userdebug", lunch)

    def test_f5_03_boardconfig_mk_architecture_and_boot(self) -> None:
        """Parse BoardConfig.mk and assert arm64, arm64-v8a, and boot header version 4."""
        bc_file = self.require_deliverable(
            self.DEVICE_TREE_DIR / "BoardConfig.mk", "M3", "BoardConfig.mk"
        )
        vars_map = MakefileParser.parse_vars(bc_file)
        self.assertEqual(vars_map.get("TARGET_ARCH"), "arm64")
        self.assertEqual(vars_map.get("TARGET_CPU_ABI"), "arm64-v8a")
        self.assertEqual(vars_map.get("BOARD_BOOT_HEADER_VERSION"), "4")

    def test_f5_04_device_mk_product_packages(self) -> None:
        """Parse device.mk and assert it inherits vendor tree and defines product packages."""
        dev_mk = self.require_deliverable(
            self.DEVICE_TREE_DIR / "device.mk", "M3", "device.mk"
        )
        content = dev_mk.read_text(encoding="utf-8")
        self.assertIn("vendor/lenovo/poplar/poplar-vendor.mk", content)
        vars_map = MakefileParser.parse_vars(dev_mk)
        self.assertIn("PRODUCT_PACKAGES", vars_map)

    def test_f5_05_device_sepolicy_and_init_scripts(self) -> None:
        """Verify device init rc script exists and sepolicy directory is configured."""
        dev_dir = self.require_deliverable(self.DEVICE_TREE_DIR, "M3", "Device Tree")
        init_rc = dev_dir / "init.mt6768.rc"
        if not init_rc.exists():
            init_rc = dev_dir / "init.poplar.rc"
        if not init_rc.exists():
            init_rc = dev_dir / "rootdir" / "etc" / "init.mt6768.rc"
        self.assertTrue(init_rc.is_file(), f"Missing device init script under {dev_dir}")
        sepolicy_dir = dev_dir / "sepolicy"
        self.assertTrue(sepolicy_dir.is_dir(), f"Missing sepolicy directory at {sepolicy_dir}")


class TestF6KernelTree(E2ETestBase):
    """Feature 6: Kernel Tree Configuration & Defconfig."""

    def test_f6_01_kernel_tree_directory_and_defconfig_presence(self) -> None:
        """Verify kernel tree contains tb311fu_defconfig in arch/arm64/configs/."""
        kernel_dir = self.require_deliverable(self.KERNEL_TREE_DIR, "M4", "Kernel Tree")
        defconfig = kernel_dir / "arch" / "arm64" / "configs" / "tb311fu_defconfig"
        self.assertTrue(defconfig.is_file(), f"tb311fu_defconfig missing at {defconfig}")

    def test_f6_02_defconfig_core_gki_symbols(self) -> None:
        """Parse tb311fu_defconfig and assert 64-bit GKI symbols."""
        defconfig = self.require_deliverable(
            self.KERNEL_TREE_DIR / "arch" / "arm64" / "configs" / "tb311fu_defconfig",
            "M4", "tb311fu_defconfig",
        )
        symbols = KconfigParser.parse_defconfig(defconfig)
        self.assertEqual(symbols.get("CONFIG_ARM64"), "y")
        self.assertEqual(symbols.get("CONFIG_ARM64_4K_PAGES"), "y")
        self.assertEqual(symbols.get("CONFIG_ARCH_MEDIATEK"), "y")
        self.assertEqual(symbols.get("CONFIG_MODULES"), "y")
        self.assertNotEqual(symbols.get("CONFIG_ANDROID_BINDER_IPC_32BIT"), "y")

    def test_f6_03_defconfig_wifi_and_subsystem_modules(self) -> None:
        """Assert CONFIG_RFKILL=m, CONFIG_CRYPTO_LIB_ARC4, and rfkill export patch."""
        defconfig = self.require_deliverable(
            self.KERNEL_TREE_DIR / "arch" / "arm64" / "configs" / "tb311fu_defconfig",
            "M4", "tb311fu_defconfig",
        )
        symbols = KconfigParser.parse_defconfig(defconfig)
        self.assertEqual(symbols.get("CONFIG_RFKILL"), "m")
        self.assertIn(symbols.get("CONFIG_CRYPTO_LIB_ARC4"), ["m", "y"])
        rfkill_patch = self.KERNEL_TREE_DIR / "patches" / "0002-wifi-rfkill-export.patch"
        self.assertTrue(rfkill_patch.is_file(), f"Missing {rfkill_patch}")

    def test_f6_04_backlight_floor_clamp_patch(self) -> None:
        """Verify backlight floor clamp patch clamps PWM >= 48 in pwm_bl.c."""
        patch_file = self.require_deliverable(
            self.KERNEL_TREE_DIR / "patches" / "0001-backlight-floor-clamp-48.patch",
            "M4", "Backlight floor clamp patch",
        )
        content = patch_file.read_text(encoding="utf-8")
        self.assertIn("pwm_bl.c", content)
        self.assertIn("48", content)

    def test_f6_05_boot_vector_assembly_tool(self) -> None:
        """Execute assemble_boot_vector.py --verify against stock boot.img."""
        tool = self.require_deliverable(
            self.KERNEL_TREE_DIR / "tools" / "assemble_boot_vector.py",
            "M4", "assemble_boot_vector.py",
        )
        content = tool.read_text(encoding="utf-8")
        self.assertIn(str(BOOT_IMG_SIZE), content)
        self.assertIn(str(VBMETA_PINNED_OFFSET), content)

        stock_boot = self.STOCK_ROM_IMAGE_DIR / "boot.img"
        proc = subprocess.run(
            [self.PYTHON_EXE, str(tool), "--verify", str(stock_boot), "--quiet"],
            capture_output=True,
            text=True,
            timeout=20,
        )
        self.assertEqual(proc.returncode, 0, f"assemble_boot_vector.py --verify failed: {proc.stderr}")


class TestF7RecoveryConfig(E2ETestBase):
    """Feature 7: Recovery Tree / Vendor Boot Configuration."""

    def test_f7_01_recovery_configuration_in_device_tree(self) -> None:
        """Verify recovery.fstab exists in device tree or recovery subfolder."""
        dev_dir = self.require_deliverable(self.DEVICE_TREE_DIR, "M3", "Device Tree")
        fstab = dev_dir / "recovery.fstab"
        if not fstab.exists():
            fstab = dev_dir / "recovery" / "root" / "system" / "etc" / "recovery.fstab"
        self.assertTrue(fstab.is_file(), f"recovery.fstab missing at {fstab}")

    def test_f7_02_vendor_boot_recovery_ramdisk_contract(self) -> None:
        """Verify BoardConfig.mk directs recovery resources into vendor_boot."""
        bc_file = self.require_deliverable(
            self.DEVICE_TREE_DIR / "BoardConfig.mk", "M3", "BoardConfig.mk"
        )
        vars_map = MakefileParser.parse_vars(bc_file)
        self.assertEqual(vars_map.get("BOARD_MOVE_RECOVERY_RESOURCES_TO_VENDOR_BOOT"), "true")
        self.assertEqual(vars_map.get("TARGET_NO_RECOVERY"), "true")

    def test_f7_03_recovery_fstab_mount_entries(self) -> None:
        """Parse recovery.fstab and assert dynamic logical partitions."""
        dev_dir = self.require_deliverable(self.DEVICE_TREE_DIR, "M3", "Device Tree")
        fstab = dev_dir / "recovery.fstab"
        if not fstab.exists():
            fstab = dev_dir / "recovery" / "root" / "system" / "etc" / "recovery.fstab"
        entries = FstabParser.parse_fstab(fstab)
        mount_points = [e["mount_point"] for e in entries]
        for mp in ["/system", "/vendor", "/product"]:
            self.assertIn(mp, mount_points, f"Mount point {mp} missing from recovery.fstab")
        for e in entries:
            if e["mount_point"] in ["/boot", "/vendor_boot", "/init_boot", "/dtbo", "/vbmeta", "/vbmeta_system", "/vbmeta_vendor"]:
                self.assertFalse(e["source"].endswith("_a"), f"Hardcoded _a suffix in recovery.fstab: {e['source']}")
                self.assertIn("slotselect", e["fs_mgr_flags"], f"Missing slotselect on {e['mount_point']}")

    def test_f7_04_fastbootd_service_and_configuration(self) -> None:
        """Assert recovery configuration or init defines fastbootd userspace endpoint."""
        dev_dir = self.require_deliverable(self.DEVICE_TREE_DIR, "M3", "Device Tree")
        init_rc = dev_dir / "init.mt6768.rc"
        if not init_rc.exists():
            init_rc = dev_dir / "init.poplar.rc"
        if not init_rc.exists():
            init_rc = dev_dir / "rootdir" / "etc" / "init.mt6768.rc"
        self.assertTrue(init_rc.is_file(), f"Init RC script missing under {dev_dir}")
        content = init_rc.read_text(encoding="utf-8", errors="ignore")
        self.assertTrue(re.search(r"fastbootd", content, re.IGNORECASE))

    def test_f7_05_vendor_ramdisk_table_entry_type(self) -> None:
        """Verify stock vendor_boot.img houses recovery as Ramdisk Table Entry 1 (type=2)."""
        vendor_boot_img = self.STOCK_ROM_IMAGE_DIR / "vendor_boot.img"
        entries = BinaryParsers.parse_vendor_ramdisk_table(vendor_boot_img)
        self.assertGreaterEqual(len(entries), 2, "Vendor ramdisk table must have >= 2 entries")
        self.assertEqual(entries[0]["ramdisk_type"], 1, "Entry 0 must be type 1 (vendor)")
        self.assertEqual(entries[1]["ramdisk_type"], 2, "Entry 1 must be type 2 (recovery)")
        self.assertEqual(entries[1]["ramdisk_name"], "recovery")


class TestF8GitAndLocalManifests(E2ETestBase):
    """Feature 8: Git Repositories, README Interfaces & Local Manifests (R4)."""

    def _resolve_manifest_xml(self) -> Path:
        manifests_dir = self.require_deliverable(self.LOCAL_MANIFESTS_DIR, "M5", "Local manifests dir")
        if self.LOCAL_MANIFEST_XML_PATH.is_file():
            return self.LOCAL_MANIFEST_XML_PATH
        xmls = sorted(manifests_dir.glob("*.xml"))
        self.assertTrue(len(xmls) > 0, f"No .xml manifest files found in {manifests_dir}")
        return xmls[0]

    def test_f8_01_tree_git_repositories_initialized(self) -> None:
        """Verify git repositories are initialized with commits in device, vendor, kernel, and manifests."""
        repos = [
            ("device/lenovo/poplar", self.DEVICE_TREE_DIR),
            ("vendor/lenovo/poplar", self.VENDOR_TREE_DIR),
            ("kernel/lenovo/poplar", self.KERNEL_TREE_DIR),
            (".repo/local_manifests", self.LOCAL_MANIFESTS_DIR),
        ]
        for label, repo_dir in repos:
            self.require_deliverable(repo_dir / ".git", "M5", f"Git repository in {label}")
            proc = GitRepoHelper.run_git(repo_dir, ["rev-parse", "--verify", "HEAD"])
            self.assertEqual(proc.returncode, 0, f"{label} has no valid HEAD commit: {proc.stderr}")

    def test_f8_02_tree_readme_documentation_interfaces(self) -> None:
        """Verify structured README.md files exist in kernel, vendor, device, and local_manifests."""
        # Kernel README already exists; check it directly, and check M5 trees via require_deliverable
        kernel_readme = self.require_deliverable(self.KERNEL_TREE_DIR / "README.md", "M4", "kernel README.md")
        self.assertGreater(kernel_readme.stat().st_size, 500)
        self.assertIn("TB311FU", kernel_readme.read_text(encoding="utf-8", errors="ignore"))

        for label, path in [
            ("vendor README.md", self.VENDOR_TREE_DIR / "README.md"),
            ("device README.md", self.DEVICE_TREE_DIR / "README.md"),
            ("local_manifests README.md", self.LOCAL_MANIFESTS_DIR / "README.md"),
        ]:
            readme = self.require_deliverable(path, "M5", label)
            text = readme.read_text(encoding="utf-8", errors="ignore")
            self.assertGreater(len(text), 300, f"{label} is too short to be genuine documentation")
            self.assertRegex(text, r"^#\s+", f"{label} missing top-level markdown heading")

    def test_f8_03_local_manifest_xml_presence_and_schema(self) -> None:
        """Verify .repo/local_manifests XML parses cleanly as a valid Android repo manifest."""
        xml_path = self._resolve_manifest_xml()
        parsed = XmlManifestParser.parse_manifest(xml_path)
        self.assertEqual(parsed.get("root_tag"), "manifest")
        self.assertGreaterEqual(len(parsed.get("projects", [])), 3)

    def test_f8_04_local_manifest_project_mappings(self) -> None:
        """Verify local manifest wires device, vendor, and kernel paths to a LineageOS branch."""
        xml_path = self._resolve_manifest_xml()
        parsed = XmlManifestParser.parse_manifest(xml_path)
        projects = parsed.get("projects", [])
        by_path = {p["path"]: p for p in projects}
        for required_path in ["device/lenovo/poplar", "vendor/lenovo/poplar", "kernel/lenovo/poplar"]:
            self.assertIn(required_path, by_path, f"Missing project path '{required_path}' in {xml_path.name}")
            proj = by_path[required_path]
            self.assertTrue(proj["name"], f"Project '{required_path}' has empty 'name' attribute")

        raw_xml = xml_path.read_text(encoding="utf-8", errors="ignore")
        self.assertRegex(raw_xml, r"lineage-\d+\.\d+", "Manifest must target a LineageOS branch revision")

    def test_f8_05_git_remotes_configured_for_github(self) -> None:
        """Verify git remote targets or manifest remotes are configured for GitHub publishing."""
        xml_path = self._resolve_manifest_xml()
        raw_xml = xml_path.read_text(encoding="utf-8", errors="ignore")
        self.assertIn("github.com", raw_xml.lower(), "Manifest should define GitHub fetch/remote URL")

        for label, repo_dir in [
            ("device/lenovo/poplar", self.DEVICE_TREE_DIR),
            ("vendor/lenovo/poplar", self.VENDOR_TREE_DIR),
            ("kernel/lenovo/poplar", self.KERNEL_TREE_DIR),
        ]:
            self.require_deliverable(repo_dir / ".git", "M5", f"Git repository in {label}")
            proc = GitRepoHelper.run_git(repo_dir, ["remote", "-v"])
            self.assertEqual(proc.returncode, 0, f"git remote -v failed in {label}: {proc.stderr}")
            self.assertIn("github.com", proc.stdout.lower(), f"{label} git remote not configured for GitHub")


class TestF9BrickRecoveryAndRelocking(E2ETestBase):
    """Feature 9: Brick Recovery & Bootloader Relocking Analysis (R5)."""

    def test_f9_01_brick_recovery_doc_presence_and_structure(self) -> None:
        """Assert BRICK_RECOVERY_AND_RELOCKING.md exists, is substantive (>5KB), and has no stubs."""
        doc = self.require_deliverable(self.BRICK_DOC_PATH, "M1", "BRICK_RECOVERY_AND_RELOCKING.md")
        self.assert_no_stubs(doc)
        self.assertGreater(doc.stat().st_size, 5_000, "BRICK_RECOVERY_AND_RELOCKING.md too small")
        content = doc.read_text(encoding="utf-8", errors="ignore")
        headings = re.findall(r"^#{1,3}\s+.+$", content, re.MULTILINE)
        self.assertGreaterEqual(len(headings), 4, "Expected structured markdown sections")

    def test_f9_02_soft_vs_hard_brick_classification(self) -> None:
        """Assert document distinguishes soft brick (Fastboot/Fastbootd) vs hard brick (BROM/Preloader)."""
        doc = self.require_deliverable(self.BRICK_DOC_PATH, "M1", "BRICK_RECOVERY_AND_RELOCKING.md")
        content = doc.read_text(encoding="utf-8", errors="ignore")
        self.assertRegex(content, r"soft\s*brick", re.IGNORECASE)
        self.assertRegex(content, r"hard\s*brick", re.IGNORECASE)
        self.assertRegex(content, r"\bfastbootd?\b", re.IGNORECASE)
        self.assertRegex(content, r"\bBROM\b", re.IGNORECASE)

    def test_f9_03_relocking_triggers_analysis(self) -> None:
        """Assert document analyzes stock flashing relock triggers (seccfg, Firmware Upgrade, Format All)."""
        doc = self.require_deliverable(self.BRICK_DOC_PATH, "M1", "BRICK_RECOVERY_AND_RELOCKING.md")
        content = doc.read_text(encoding="utf-8", errors="ignore")
        self.assertIn("seccfg", content.lower())
        self.assertRegex(content, r"Format\s*All|FormatAll", re.IGNORECASE)
        self.assertRegex(content, r"Firmware\s*Upgrade|FIRMWARE_UPGRADE", re.IGNORECASE)
        self.assertRegex(content, r"fastboot\s+(oem|flashing)\s+lock", re.IGNORECASE)

    def test_f9_04_relocking_prevention_and_safe_flashing(self) -> None:
        """Assert document provides step-by-step safe flashing procedures preventing accidental relocking."""
        doc = self.require_deliverable(self.BRICK_DOC_PATH, "M1", "BRICK_RECOVERY_AND_RELOCKING.md")
        content = doc.read_text(encoding="utf-8", errors="ignore")
        self.assertRegex(content, r"Download\s*Only", re.IGNORECASE)
        self.assertRegex(content, r"prevent|preserve|avoid.*relock", re.IGNORECASE)

    def test_f9_05_brom_disaster_recovery_and_nvram_protection(self) -> None:
        """Assert document details BROM mtkclient recovery and NVRAM/NVDATA/protect1/2/proinfo protection."""
        doc = self.require_deliverable(self.BRICK_DOC_PATH, "M1", "BRICK_RECOVERY_AND_RELOCKING.md")
        content = doc.read_text(encoding="utf-8", errors="ignore")
        self.assertRegex(content, r"\bmtkclient\b", re.IGNORECASE)
        for part in ["nvram", "nvdata", "protect1", "protect2", "proinfo"]:
            self.assertIn(part, content.lower(), f"Protected partition '{part}' missing from brick recovery doc")


class TestF10IntegrityValidation(E2ETestBase):
    """Feature 10: E2E Integrity, Anti-Cheating & Build Validation."""

    def test_f10_01_e2e_tree_interlinking(self) -> None:
        """Verify interlinking between device.mk and poplar-vendor.mk."""
        dev_mk = self.require_deliverable(self.DEVICE_TREE_DIR / "device.mk", "M3", "device.mk")
        content = dev_mk.read_text(encoding="utf-8")
        self.assertIn("vendor/lenovo/poplar/poplar-vendor.mk", content)

    def test_f10_02_zero_stubs_and_mocks_audit(self) -> None:
        """Verify research doc, vendor/kernel scripts, and device tree are free of 0-byte stubs."""
        self.assert_no_stubs(self.RESEARCH_DOC_PATH)
        self.assert_no_stubs(self.GENERATE_SN_SCRIPT_PATH)
        if self.KERNEL_TREE_DIR.exists():
            for p in [
                self.KERNEL_TREE_DIR / "tools" / "assemble_boot_vector.py",
                self.KERNEL_TREE_DIR / "patches" / "0001-backlight-floor-clamp-48.patch",
            ]:
                if p.is_file():
                    self.assert_no_stubs(p)
        if self.DEVICE_TREE_DIR.exists():
            for root, _, files in os.walk(self.DEVICE_TREE_DIR):
                if ".git" in root.split(os.sep):
                    continue
                for f in files:
                    self.assert_no_stubs(Path(root) / f)

    def test_f10_03_forensic_cleanliness_no_git_corruption(self) -> None:
        """Assert zero git merge conflict markers in research doc and tree files."""
        content = self.RESEARCH_DOC_PATH.read_text(encoding="utf-8")
        for marker in ["<<<<<<<", "=======", ">>>>>>>"]:
            self.assertNotIn(marker, content, f"Found git conflict marker '{marker}' in research doc")

    def test_f10_04_android_build_compliance(self) -> None:
        """Assert research document and vendor makefiles terminate with standard newline."""
        self.assert_strict_newline(self.RESEARCH_DOC_PATH)
        for mk_name in ["Android.mk", "BoardConfigVendor.mk", "poplar-vendor.mk"]:
            mk_path = self.VENDOR_TREE_DIR / mk_name
            if mk_path.is_file():
                self.assert_strict_newline(mk_path)

    def test_f10_05_documentation_traceability_to_trees(self) -> None:
        """Assert codename (poplar) and board (tb8786p1_64_k66) match across documentation and vendor tree."""
        content = self.RESEARCH_DOC_PATH.read_text(encoding="utf-8")
        self.assertIn(DEVICE_CODENAME, content)
        self.assertIn(BOARD_PLATFORM, content)
        poplar_vendor = self.VENDOR_TREE_DIR / "poplar-vendor.mk"
        if poplar_vendor.is_file():
            self.assertIn(DEVICE_CODENAME, poplar_vendor.read_text(encoding="utf-8", errors="ignore"))
