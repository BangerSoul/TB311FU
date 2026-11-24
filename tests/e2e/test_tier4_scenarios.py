"""Tier 4: Real-World Application Scenarios Test Suite.
Simulates end-to-end build walks, proprietary blob extraction, flashing workflows,
boot vector assembly, repo manifest / brick recovery audits, and delivery completeness.
"""

from __future__ import annotations

import gzip
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

from tests.e2e.common import (
    AVB_MAGIC,
    BOOT_IMG_SIZE,
    E2ETestBase,
    GitRepoHelper,
    KconfigParser,
    MakefileParser,
    ProprietaryParser,
    VBMETA_PINNED_OFFSET,
    XmlManifestParser,
    BinaryParsers,
)


class TestTier4RealWorldScenarios(E2ETestBase):
    """End-to-End Real-World Scenario Simulation Test Cases."""

    def test_scenario_01_lineageos_build_environment_tree_syntax_walk(self) -> None:
        """Scenario 1: LineageOS Build Environment Tree Syntax & Dependency Walk.
        Simulates: source build/envsetup.sh && lunch lineage_poplar-userdebug
        Verifies dependency DAG: AndroidProducts.mk -> lineage_poplar.mk -> device.mk -> BoardConfig.mk.
        """
        ap_mk = self.require_deliverable(
            self.DEVICE_TREE_DIR / "AndroidProducts.mk", "M3", "AndroidProducts.mk"
        )
        ap_vars = MakefileParser.parse_vars(ap_mk)
        choices = ap_vars.get("COMMON_LUNCH_CHOICES", "")
        self.assertIn("lineage_poplar-userdebug", choices, "LUNCH choices missing lineage_poplar-userdebug")

        lineage_mk = self.require_deliverable(
            self.DEVICE_TREE_DIR / "lineage_poplar.mk", "M3", "lineage_poplar.mk"
        )
        lineage_content = lineage_mk.read_text(encoding="utf-8")
        self.assertIn("device/lenovo/poplar/device.mk", lineage_content)

        dev_mk = self.require_deliverable(
            self.DEVICE_TREE_DIR / "device.mk", "M3", "device.mk"
        )
        dev_content = dev_mk.read_text(encoding="utf-8")
        self.assertIn("vendor/lenovo/poplar/poplar-vendor.mk", dev_content)

        bc_mk = self.require_deliverable(
            self.DEVICE_TREE_DIR / "BoardConfig.mk", "M3", "BoardConfig.mk"
        )
        bc_content = bc_mk.read_text(encoding="utf-8")
        self.assertTrue(re.search(r"include.*BoardConfigVendor\.mk", bc_content))

        # Verify zero duplicate PRODUCT_COPY_FILES across device.mk & poplar-vendor.mk,
        # zero manifest.xml collision with DEVICE_MANIFEST_FILE, and full BUILD_PREBUILT coverage.
        vendor_mk = self.require_deliverable(
            self.VENDOR_TREE_DIR / "poplar-vendor.mk", "M2", "poplar-vendor.mk"
        )
        vendor_content = vendor_mk.read_text(encoding="utf-8")
        dev_dsts = set(re.findall(r":(\$\([^\)]+\)/[^\s\\]+)", dev_content))
        ven_dsts = set(re.findall(r":(\$\([^\)]+\)/[^\s\\]+)", vendor_content))
        self.assertEqual(sorted(dev_dsts & ven_dsts), [], "Duplicate PRODUCT_COPY_FILES targets detected")
        self.assertNotIn("$(TARGET_COPY_OUT_VENDOR)/etc/vintf/manifest.xml", ven_dsts)
        self.assertNotIn("$(TARGET_COPY_OUT_VENDOR)/etc/vintf/manifest.xml", dev_dsts)

        android_mk = self.require_deliverable(
            self.VENDOR_TREE_DIR / "Android.mk", "M2", "vendor Android.mk"
        )
        amk_content = android_mk.read_text(encoding="utf-8")
        prebuilt_mods = set(re.findall(r"^\s*LOCAL_MODULE\s*:=\s*(\S+)", amk_content, re.MULTILINE))
        vendor_vars = MakefileParser.parse_vars(vendor_mk)
        vendor_pkgs = {p.strip() for p in vendor_vars.get("PRODUCT_PACKAGES", "").split() if p.strip()}
        self.assertGreater(len(vendor_pkgs), 50)
        missing_prebuilts = sorted(vendor_pkgs - prebuilt_mods)
        self.assertEqual(missing_prebuilts, [], f"Missing BUILD_PREBUILT rules in vendor Android.mk: {missing_prebuilts}")
        self.assertIn("include $(BUILD_PREBUILT)", amk_content)

    def test_scenario_02_proprietary_blob_extraction_reproducibility(self) -> None:
        """Scenario 2: Proprietary Blob Extraction Reproducibility & Disk Integrity.
        Verifies proprietary-files.txt entries cleanly strip flags/args, resolve to valid
        relative paths, and match staged non-empty files in vendor/lenovo/poplar/proprietary/.
        """
        prop_files = self.require_deliverable(
            self.VENDOR_TREE_DIR / "proprietary-files.txt", "M2", "Proprietary files list"
        )
        prop_dir = self.require_deliverable(
            self.VENDOR_TREE_DIR / "proprietary", "M2", "Proprietary blobs folder"
        )
        cleaned_paths = ProprietaryParser.parse_entries(prop_files)
        self.assertGreaterEqual(len(cleaned_paths), 150, "Expected >= 150 proprietary entries")

        for p in cleaned_paths:
            self.assertFalse(p.startswith("/"), f"Proprietary path '{p}' must be relative, not absolute")
            self.assertNotIn("..", p, f"Proprietary path '{p}' cannot contain path traversals")
            self.assertTrue((prop_dir / p).is_file(), f"Staged blob missing for '{p}'")

        joined = " ".join(cleaned_paths)
        self.assertIn("hwcomposer.mt6768.so", joined)
        self.assertIn("libGLES_mali.so", joined)

    def test_scenario_03_fastbootd_virtual_ab_flash_workflow_simulation(self) -> None:
        """Scenario 3: Fastbootd Virtual A/B Flash Workflow Simulation.
        Asserts domain separation between bootloader fastboot (static physical partitions)
        and userspace fastbootd (logical dynamic partitions inside super).
        """
        partitions = BinaryParsers.parse_54_partitions_from_log(self.BROM_LOG_PATH)
        physical_names = {p["name"] for p in partitions}

        static_targets = ["boot_a", "vendor_boot_a", "init_boot_a", "dtbo_a", "vbmeta_a"]
        for target in static_targets:
            self.assertIn(
                target, physical_names,
                f"LK Fastboot static target '{target}' does not exist in physical partition table",
            )

        dynamic_targets = ["system_a", "vendor_a", "product_a", "system_ext_a"]
        for target in dynamic_targets:
            self.assertNotIn(
                target, physical_names,
                f"Architecture violation: dynamic target '{target}' found directly in physical GPT",
            )

        self.assertIn("super", physical_names, "Physical 'super' container missing")

        super_empty = self.STOCK_ROM_IMAGE_DIR / "super_empty.img"
        lp_info = BinaryParsers.parse_lp_metadata(super_empty)
        self.assertEqual(lp_info.get("geometry_magic"), 0x616c4467)
        self.assertEqual(lp_info.get("header_magic"), 0x414c5030)
        self.assertGreater(lp_info.get("partitions_num", 0), 0)

    def test_scenario_04_kernel_defconfig_and_boot_vector_assembler_execution(self) -> None:
        """Scenario 4: Kernel Defconfig & Boot Vector Assembler Execution Validation.
        Verifies stock boot.img AVB layout, tb311fu_defconfig GKI symbols, and genuinely
        executes assemble_boot_vector.py to build + verify a 32 MiB boot vector in temp space.
        """
        stock_boot = self.STOCK_ROM_IMAGE_DIR / "boot.img"
        self.assertEqual(stock_boot.stat().st_size, BOOT_IMG_SIZE)

        hdr_info = BinaryParsers.parse_boot_header_v4(stock_boot)
        self.assertEqual(hdr_info.get("magic"), b"ANDROID!")
        self.assertEqual(hdr_info.get("header_version"), 4)

        avb_info = BinaryParsers.parse_avb_footer(stock_boot)
        self.assertEqual(avb_info.get("magic"), AVB_MAGIC)

        defconfig = self.require_deliverable(
            self.KERNEL_TREE_DIR / "arch" / "arm64" / "configs" / "tb311fu_defconfig",
            "M4", "tb311fu_defconfig",
        )
        symbols = KconfigParser.parse_defconfig(defconfig)
        self.assertEqual(symbols.get("CONFIG_ARM64"), "y")
        self.assertEqual(symbols.get("CONFIG_ARM64_4K_PAGES"), "y")
        self.assertEqual(symbols.get("CONFIG_RFKILL"), "m")

        tool = self.require_deliverable(
            self.KERNEL_TREE_DIR / "tools" / "assemble_boot_vector.py",
            "M4", "assemble_boot_vector.py",
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            synth_kernel = tmp / "Image.gz"
            synth_kernel.write_bytes(gzip.compress(b"ARM64\x00" + b"TB311FU_KERNEL_PAYLOAD" * 64))
            assembled_boot = tmp / "assembled_boot.img"

            proc_asm = subprocess.run(
                [
                    self.PYTHON_EXE,
                    str(tool),
                    "--kernel", str(synth_kernel),
                    "--stock-boot", str(stock_boot),
                    "--output", str(assembled_boot),
                    "--quiet",
                ],
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertEqual(proc_asm.returncode, 0, f"assemble_boot_vector.py assemble failed: {proc_asm.stderr}")
            self.assertTrue(assembled_boot.is_file())
            self.assertEqual(assembled_boot.stat().st_size, BOOT_IMG_SIZE)

            # Verify assembled image passes --verify and places VBMeta at 0xDE3000
            proc_ver = subprocess.run(
                [self.PYTHON_EXE, str(tool), "--verify", str(assembled_boot), "--quiet"],
                capture_output=True,
                text=True,
                timeout=20,
            )
            self.assertEqual(proc_ver.returncode, 0, f"assemble_boot_vector.py --verify failed on assembled image: {proc_ver.stderr}")
            vb_magic = self.read_bytes_slice(assembled_boot, VBMETA_PINNED_OFFSET, 4)
            self.assertEqual(vb_magic, b"AVB0")

            # Also test embedded OEM_VBMETA_PAYLOAD_B64 fallback without stock_boot_source
            import base64, hashlib, importlib.util
            spec = importlib.util.spec_from_file_location("assemble_boot_vector", str(tool))
            abv = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(abv)
            raw_vb = base64.b64decode(abv.OEM_VBMETA_PAYLOAD_B64)
            self.assertEqual(len(raw_vb), 2432)
            self.assertEqual(
                hashlib.sha256(raw_vb).hexdigest(),
                "56c29e7692aae205e7eda2912be53f3d6a419125ab61414052d367c395f057ba",
            )
            self.assertEqual(abv._validate_vbmeta_block(raw_vb), raw_vb)

            orig_resolve = abv.resolve_existing_path
            abv.resolve_existing_path = lambda *args, **kwargs: (
                orig_resolve(*args, **kwargs)
                if any(a and str(a).endswith("Image.gz") for a in args)
                else None
            )
            try:
                fallback_boot = tmp / "fallback_boot.img"
                abv.assemble_boot_vector(kernel_source=synth_kernel, output_path=fallback_boot, verbose=False)
            finally:
                abv.resolve_existing_path = orig_resolve
            res = abv.verify_boot_vector(fallback_boot, verbose=False)
            self.assertTrue(res.get("invariant_satisfied"))

    def test_scenario_05_full_delivery_package_completeness(self) -> None:
        """Scenario 5: Full Delivery Package Completeness & Anti-Cheating Verification.
        Verifies core research docs, stock ROM assets, and E2E test infrastructure files.
        """
        self.assertTrue(self.RESEARCH_DOC_PATH.is_file(), "Technical research document missing")
        self.assertGreater(self.RESEARCH_DOC_PATH.stat().st_size, 30_000)
        self.assert_no_stubs(self.RESEARCH_DOC_PATH)

        self.assertTrue(self.STOCK_ROM_IMAGE_DIR.is_dir())
        self.assertTrue((self.STOCK_ROM_IMAGE_DIR / "boot.img").is_file())
        self.assertTrue((self.STOCK_ROM_IMAGE_DIR / "vendor_boot.img").is_file())
        self.assertTrue((self.STOCK_ROM_IMAGE_DIR / "super.img").is_file())

        self.assertTrue((self.WORKSPACE_ROOT / "TEST_INFRA.md").is_file())
        self.assertTrue((self.WORKSPACE_ROOT / "tests" / "run_e2e_tests.ps1").is_file())
        self.assertTrue((self.WORKSPACE_ROOT / "tests" / "verify_m1_research.ps1").is_file())
        self.assertTrue((self.WORKSPACE_ROOT / "tests" / "e2e" / "common.py").is_file())
        self.assertTrue((self.WORKSPACE_ROOT / "tests" / "e2e" / "test_tier1_feature_coverage.py").is_file())
        self.assertTrue((self.WORKSPACE_ROOT / "tests" / "e2e" / "test_tier2_boundary_corner.py").is_file())
        self.assertTrue((self.WORKSPACE_ROOT / "tests" / "e2e" / "test_tier3_cross_feature.py").is_file())
        self.assertTrue((self.WORKSPACE_ROOT / "tests" / "e2e" / "test_tier4_scenarios.py").is_file())

    def test_scenario_06_repo_sync_manifest_and_brick_recovery_audit(self) -> None:
        """Scenario 6: Repo Sync Local Manifest & Safe Unbrick / Relock Prevention Audit.
        Validates end-to-end R4 (git repos + local manifests XML) and R5 (brick recovery &
        bootloader relocking prevention workflow).
        """
        brick_doc = self.require_deliverable(self.BRICK_DOC_PATH, "M1", "BRICK_RECOVERY_AND_RELOCKING.md")
        brick_text = brick_doc.read_text(encoding="utf-8", errors="ignore")
        self.assertRegex(brick_text, r"Download\s*Only", re.IGNORECASE)
        self.assertIn("seccfg", brick_text.lower())

        manifests_dir = self.require_deliverable(self.LOCAL_MANIFESTS_DIR, "M5", "Local manifests dir")
        xml_path = self.LOCAL_MANIFEST_XML_PATH if self.LOCAL_MANIFEST_XML_PATH.is_file() else sorted(manifests_dir.glob("*.xml"))[0]
        manifest = XmlManifestParser.parse_manifest(xml_path)
        self.assertEqual(manifest.get("root_tag"), "manifest")
        paths = {p["path"] for p in manifest.get("projects", [])}
        self.assertTrue({"device/lenovo/poplar", "vendor/lenovo/poplar", "kernel/lenovo/poplar"}.issubset(paths))

        for rel in ["device/lenovo/poplar", "vendor/lenovo/poplar", "kernel/lenovo/poplar", ".repo/local_manifests"]:
            repo_dir = self.WORKSPACE_ROOT / rel
            self.require_deliverable(repo_dir / ".git", "M5", f"Git repo {rel}")
            proc = GitRepoHelper.run_git(repo_dir, ["rev-parse", "--verify", "HEAD"])
            self.assertEqual(proc.returncode, 0, f"Git HEAD check failed in {rel}")
