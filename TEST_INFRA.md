# E2E Test Infra: Lenovo TB311FU LineageOS Bringup

## Test Philosophy
- **Opaque-Box & Requirement-Driven**: Tests are designed directly from `ORIGINAL_REQUEST.md` specifications (R1–R5), `PROJECT.md § Feature Inventory` (Features 1–17), device architecture ground truths, and acceptance criteria without coupling to internal generator scripts or mock abstractions.
- **Strict Anti-Cheating & Integrity First**: Tests enforce genuine implementations, validating actual binary sizes, mathematical partition alignments, cryptographic hashes, tool execution outputs, XML/git metadata, and syntax conformance. Zero-byte files, stub functions, and mock bypasses are rejected.
- **Methodology**: 4-Tier Systematic Hierarchy:
  1. Category-Partition Equivalence Class Testing (Tier 1: Feature Coverage, >=5 tests per feature)
  2. Boundary Value Analysis & Hardware Invariant Constraints (Tier 2: Boundary & Corner Cases, >=5 tests per feature)
  3. Pairwise Combinatorial Integration Testing (Tier 3: Cross-Feature Interactions)
  4. Real-World Compiler, Repo Sync & Flashing Lifecycle Simulations (Tier 4: Real-World Workload Scenarios)

## Feature Inventory & Requirement Mapping
| # | E2E Feature Group | `PROJECT.md` Features Covered | Source (`ORIGINAL_REQUEST.md`) | Tier 1 | Tier 2 | Tier 3 |
|---|-------------------|-------------------------------|--------------------------------|:------:|:------:|:------:|
| 1 | Stock ROM Discovery, Hashes & Super Geometry | #1 Stock ROM Discovery, #6 Super Partition Geometry | R1 | 5 | 5 | ✓ |
| 2 | Technical Research, SoC, 54-Partition Map & Unlock Token | #2 SoC Analysis, #3 54-Partition Map, #4 Unlock Token, #5 BROM Unlock | R1, R2 | 5 | 5 | ✓ |
| 3 | Sibling Devices Ecosystem & Platform Quirks | #14 Sibling Devices Ecosystem | R1, R2 | 5 | 5 | ✓ |
| 4 | Stock ROM Unpack, Proprietary Blobs & Vendor Tree | #6 Super Geometry, #7 Proprietary Blobs, #8 Vendor Tree | R3 | 5 | 5 | ✓ |
| 5 | LineageOS Device Tree (`device/lenovo/poplar`) | #9 Device Tree Repository | R3 | 5 | 5 | ✓ |
| 6 | Kernel Tree, Defconfig & Boot Vector Tool | #11 Kernel Tree & Config | R3 | 5 | 5 | ✓ |
| 7 | Recovery & Vendor Boot Integration | #10 Recovery Integration | R3 | 5 | 5 | ✓ |
| 8 | Git Repositories & Local Manifests | #12 Git Repositories Setup, #13 Local Manifests Config | R4 | 5 | 5 | ✓ |
| 9 | Brick Recovery & Bootloader Relocking Analysis | #5 BROM Backup, #15 Brick Recovery, #16 Relocking Triggers | R5 | 5 | 5 | ✓ |
| 10 | E2E Integrity, Anti-Cheating & Build Compliance | #17 E2E Automated Test Suite | Acceptance | 5 | 5 | ✓ |

## Test Architecture
- **Location**: `tests/e2e/` (plus M1 empirical ground-truth script `tests/verify_m1_research.ps1`)
- **Runner Executables**:
  - Primary PowerShell wrapper: `tests/run_e2e_tests.ps1` (also mirrored at root `run_e2e_tests.ps1`)
  - Python CLI runner: `tests/e2e/run_tests.py`
- **Zero External Dependencies**: Built entirely on Python 3 standard library (`unittest`, `argparse`, `json`, `hashlib`, `re`, `pathlib`, `struct`, `subprocess`, `tempfile`, `xml.etree.ElementTree`) ensuring instant execution on any system with Python 3.10+.
- **Invocation**:
  - PowerShell (canonical): `powershell -ExecutionPolicy Bypass -File tests\run_e2e_tests.ps1`
  - PowerShell (verbose): `powershell -ExecutionPolicy Bypass -File tests\run_e2e_tests.ps1 -All -Format verbose`
  - PowerShell (strict): `powershell -ExecutionPolicy Bypass -File tests\run_e2e_tests.ps1 -All -Strict`
  - Direct Python: `python tests/e2e/run_tests.py --all`
  - Tier filtering: `python tests/e2e/run_tests.py --tier 1` (or `--tier 2`, `--tier 3`, `--tier 4`)
  - Feature filtering: `python tests/e2e/run_tests.py --feature 1` (Features 1 through 10)
  - Output formats: `--format summary` (default), `--format verbose`, `--format tap` (TAP v13), `--format json`
- **Pass/Fail Semantics**:
  - Exit code `0`: All selected tests passed (pending downstream milestones skip with explicit `[PENDING MILESTONE ...]` diagnostic unless `-Strict` / `--strict` is set).
  - Exit code `1`: One or more tests failed or errored (or a required deliverable is missing under `--strict`).
  - Exit code `2`: Configuration error (e.g., invalid arguments, missing Python environment, or invalid ROM/workspace path).

## Directory & File Layout
```
c:\Users\iamsh\OneDrive\Desktop\Projects\ArrowOS-TB311FU\
├── run_e2e_tests.ps1                        # Root PowerShell convenience wrapper
├── TEST_INFRA.md                            # This architecture specification
├── TEST_READY.md                            # Readiness and test execution checklist
└── tests/
    ├── run_e2e_tests.ps1                    # Canonical PowerShell E2E test runner wrapper
    ├── verify_m1_research.ps1               # M1 empirical hash, header & 54-partition verifier
    └── e2e/
        ├── __init__.py                      # Package marker
        ├── common.py                        # Shared constants, path resolvers, binary/config parsers
        ├── test_tier1_feature_coverage.py   # Tier 1: Feature Coverage (50 tests; 5 per feature)
        ├── test_tier2_boundary_corner.py    # Tier 2: Boundary & Corner Cases (50 tests; 5 per feature)
        ├── test_tier3_cross_feature.py      # Tier 3: Cross-Feature Combinations (10 pairwise tests)
        ├── test_tier4_scenarios.py          # Tier 4: Real-World Scenarios (6 end-to-end scenarios)
        └── run_tests.py                     # Standalone CLI Test Runner
```

## Real-World Application Scenarios (Tier 4)
| # | Scenario | Features Exercised | Complexity |
|---|----------|--------------------|------------|
| 1 | LineageOS Build Environment Tree Syntax & Dependency Walk | F5, F4, F6, F7 | High |
| 2 | Proprietary Blob Extraction Reproducibility & Disk Integrity | F4, F1 | High |
| 3 | Fastbootd Virtual A/B Flash Workflow Simulation | F1, F2, F5, F7 | High |
| 4 | Kernel Defconfig & Boot Vector Assembler Execution Validation | F6, F1, F2 | High |
| 5 | Full Delivery Package Completeness & Anti-Cheating Audit | F1–F10 | High |
| 6 | Repo Sync Local Manifest & Brick/Relock Safe Flashing Audit | F8, F9, F2 | High |

## Coverage Thresholds
- **Tier 1**: 50 tests (exactly 5 per feature across all 10 feature groups).
- **Tier 2**: 50 tests (exactly 5 per feature across all 10 feature groups).
- **Tier 3**: 10 tests (pairwise combinatorial integration across all interfaces).
- **Tier 4**: 6 realistic end-to-end application scenarios.
- **Total Suite Volume**: 116 executable E2E tests (plus 5-stage M1 PowerShell empirical verifier).
