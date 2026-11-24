# TEST_READY: Lenovo TB311FU LineageOS Bringup E2E Test Suite

**Status**: READY  
**Date**: 2026-11-24  
**Workspace**: `c:\Users\iamsh\OneDrive\Desktop\Projects\ArrowOS-TB311FU`  
**Infrastructure Spec**: `TEST_INFRA.md`  

---

## Canonical Execution Commands

```powershell
# Full 4-tier E2E test suite (default summary matrix, exit code 0 on pass/pending-milestone skips)
powershell -ExecutionPolicy Bypass -File tests\run_e2e_tests.ps1

# Verbose per-test diagnostics
powershell -ExecutionPolicy Bypass -File tests\run_e2e_tests.ps1 -All -Format verbose

# Strict mode (treats pending downstream deliverables as failures instead of skips)
powershell -ExecutionPolicy Bypass -File tests\run_e2e_tests.ps1 -All -Strict

# Filter by Tier (1..4) or Feature (1..10) or Format (summary|verbose|tap|json)
powershell -ExecutionPolicy Bypass -File tests\run_e2e_tests.ps1 -Tier 1 -Format tap
powershell -ExecutionPolicy Bypass -File tests\run_e2e_tests.ps1 -Feature 4 -Format verbose

# M1 Empirical Ground-Truth Verification (SHA-256/MD5, Boot v4 headers, EROFS, 54-partition BROM concordance)
powershell -ExecutionPolicy Bypass -File tests\verify_m1_research.ps1
```

---

## Feature Checklist (`PROJECT.md § Feature Inventory` & `ORIGINAL_REQUEST.md` R1–R5)

| # | `PROJECT.md` Feature | E2E Coverage Group | Tier 1 | Tier 2 | Tier 3 | Tier 4 | Current Status |
|---|---|---|---|---|---|---|---|
| 1 | Stock ROM Discovery & Inventory | F1 | ✓ (5) | ✓ (5) | ✓ | ✓ | PASS (10/10) |
| 2 | SoC & Architecture Analysis | F2 | ✓ (5) | ✓ (5) | ✓ | ✓ | PASS (10/10) |
| 3 | 54-Partition Storage Mapping | F1, F2 | ✓ | ✓ | ✓ | ✓ | PASS |
| 4 | Bootloader Unlocking Token (`sn.img` / `generate_sn_token.py`) | F2 | ✓ | ✓ | ✓ | ✓ | PASS |
| 5 | BROM Disaster Unlock & Backup (`mtkclient`, `seccfg`) | F2, F9 | ✓ | ✓ | ✓ | ✓ | PASS (F2) / Pending `BRICK_RECOVERY_AND_RELOCKING.md` (F9) |
| 6 | Dynamic Super Partition Geometry (11.00 GiB / 14 logical / EROFS) | F1, F4 | ✓ | ✓ | ✓ | ✓ | PASS |
| 7 | Proprietary Blob Extraction (`proprietary-files.txt`, 473 blobs) | F4 | ✓ | ✓ | ✓ | ✓ | PASS (12/12) |
| 8 | Vendor Tree Repository (`vendor/lenovo/poplar`) | F4 | ✓ | ✓ | ✓ | ✓ | PASS (12/12) |
| 9 | Device Tree Repository (`device/lenovo/poplar`) | F5 | ✓ (5) | ✓ (5) | ✓ | ✓ | Pending M3 (`device/lenovo/poplar`) |
| 10 | Recovery Integration (Boot v4 `vendor_boot` Entry 1) | F7 | ✓ (5) | ✓ (5) | ✓ | ✓ | PASS (7/12; 5 pending M3) |
| 11 | Kernel Tree & Config (`kernel/lenovo/poplar`, `tb311fu_defconfig`, `assemble_boot_vector.py`) | F6 | ✓ (5) | ✓ (5) | ✓ | ✓ | PASS (12/13; 1 pending M3 `BoardConfig.mk`) |
| 12 | Git Repositories Setup (`.git`, commits, `README.md`, GitHub remotes) | F8 | ✓ (5) | ✓ (5) | ✓ | ✓ | Pending M5 |
| 13 | Local Manifests Configuration (`.repo/local_manifests/poplar.xml`) | F8 | ✓ | ✓ | ✓ | ✓ | Pending M5 |
| 14 | Sibling Devices Ecosystem (TB125FU, TB330FU, TB310FU, Redmi 9 `lancelot`) | F3 | ✓ (5) | ✓ (5) | — | ✓ | PASS (10/10) |
| 15 | Brick Recovery Analysis (`BRICK_RECOVERY_AND_RELOCKING.md`) | F9 | ✓ (5) | ✓ (5) | ✓ | ✓ | Pending M1 (`BRICK_RECOVERY_AND_RELOCKING.md`) |
| 16 | Bootloader Relocking Triggers & Safe Flashing Prevention | F9 | ✓ | ✓ | ✓ | ✓ | Pending M1 (`BRICK_RECOVERY_AND_RELOCKING.md`) |
| 17 | E2E Automated Test Suite (Anti-Cheating & Build Compliance) | F10 | ✓ (5) | ✓ (5) | ✓ | ✓ | PASS (11/13; 2 pending M3/M1) |

---

## Baseline Verification Summary

- **Command**: `powershell -ExecutionPolicy Bypass -File tests\run_e2e_tests.ps1`
- **Total Tests**: 116 (Tier 1: 50, Tier 2: 50, Tier 3: 10, Tier 4: 6)
- **Passed**: 73
- **Failed**: 0
- **Errors**: 0
- **Skipped**: 43 (explicit `[PENDING MILESTONE M1/M3/M5]` skips for downstream deliverables not yet generated)
- **Exit Code**: `0`
- **M1 Empirical Script** (`tests\verify_m1_research.ps1`): All 6 stages passed (`0 ERRORS`).
