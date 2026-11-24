#!/usr/bin/env python3
"""
================================================================================
E2E Standalone Test Runner CLI for Lenovo TB311FU LineageOS Bringup
================================================================================
Pure Python standard library implementation with zero external dependencies.
Supports 4-tier test execution, feature filtering, TAP v13, JSON, and summary reporting.
Exit codes: 0 (PASS), 1 (FAIL), 2 (CONFIG_ERROR).
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import os
from pathlib import Path
import re
import sys
import time
import unittest
from typing import Any, Dict, List, Optional, Tuple

# Add workspace root to sys.path so tests can import tests.e2e.common
SCRIPT_DIR = Path(__file__).resolve().parent
WORKSPACE_ROOT = SCRIPT_DIR.parent.parent.resolve()
if str(WORKSPACE_ROOT) not in sys.path:
    sys.path.insert(0, str(WORKSPACE_ROOT))


# ==============================================================================
# TEST CASE RESULT RECORD
# ==============================================================================

class TestRecord:
    def __init__(self, test: unittest.TestCase, status: str, message: str = "", duration: float = 0.0):
        self.test_id = test.id()
        self.method_name = test._testMethodName
        self.class_name = test.__class__.__name__
        self.module_name = test.__class__.__module__
        self.status = status  # "PASS", "FAIL", "ERROR", "SKIP"
        self.message = message.strip()
        self.duration = duration

        # Deduce Tier
        if "tier1" in self.module_name:
            self.tier = 1
        elif "tier2" in self.module_name:
            self.tier = 2
        elif "tier3" in self.module_name:
            self.tier = 3
        elif "tier4" in self.module_name:
            self.tier = 4
        else:
            self.tier = 0

        # Deduce Feature (1..10)
        self.feature = self._deduce_feature()

    def _deduce_feature(self) -> int:
        name = self.test_id.lower()
        if "f10_" in name or "testf10" in name:
            return 10
        if "f1_" in name or "testf1" in name:
            return 1
        if "f2_" in name or "testf2" in name:
            return 2
        if "f3_" in name or "testf3" in name:
            return 3
        if "f4_" in name or "testf4" in name:
            return 4
        if "f5_" in name or "testf5" in name:
            return 5
        if "f6_" in name or "testf6" in name:
            return 6
        if "f7_" in name or "testf7" in name:
            return 7
        if "f8_" in name or "testf8" in name:
            return 8
        if "f9_" in name or "testf9" in name:
            return 9
        # Cross-feature and scenarios feature mapping
        if "scenario_01" in name or "pair_01" in name or "pair_02" in name:
            return 5
        if "scenario_02" in name or "pair_07" in name:
            return 4
        if "scenario_03" in name or "pair_05" in name:
            return 7
        if "scenario_04" in name or "pair_03" in name or "pair_06" in name:
            return 6
        if "scenario_06" in name or "pair_09" in name:
            return 8
        if "pair_10" in name:
            return 9
        if "scenario_05" in name or "pair_04" in name or "pair_08" in name:
            return 10
        return 0


# ==============================================================================
# CUSTOM TEST RESULT COLLECTOR
# ==============================================================================

class E2ETestResult(unittest.TestResult):
    def __init__(self, failfast: bool = False):
        super().__init__()
        self.failfast = failfast
        self.records: List[TestRecord] = []
        self._start_time = 0.0

    def startTest(self, test: unittest.TestCase) -> None:
        super().startTest(test)
        self._start_time = time.perf_counter()

    def addSuccess(self, test: unittest.TestCase) -> None:
        super().addSuccess(test)
        duration = time.perf_counter() - self._start_time
        self.records.append(TestRecord(test, "PASS", duration=duration))

    def addFailure(self, test: unittest.TestCase, err: Tuple[Any, ...]) -> None:
        super().addFailure(test, err)
        duration = time.perf_counter() - self._start_time
        msg = self._exc_info_to_string(err, test)
        self.records.append(TestRecord(test, "FAIL", message=msg, duration=duration))
        if self.failfast:
            self.stop()

    def addError(self, test: unittest.TestCase, err: Tuple[Any, ...]) -> None:
        super().addError(test, err)
        duration = time.perf_counter() - self._start_time
        msg = self._exc_info_to_string(err, test)
        self.records.append(TestRecord(test, "ERROR", message=msg, duration=duration))
        if self.failfast:
            self.stop()

    def addSkip(self, test: unittest.TestCase, reason: str) -> None:
        super().addSkip(test, reason)
        duration = time.perf_counter() - self._start_time
        self.records.append(TestRecord(test, "SKIP", message=reason, duration=duration))


# ==============================================================================
# REPORT FORMATTERS
# ==============================================================================

class SummaryFormatter:
    FEATURE_NAMES = {
        1: "Stock ROM, Hashes & Super Geom",
        2: "Tech Docs, 54-Part & Token/BROM",
        3: "Sibling Device Ecosystem",
        4: "Vendor Blobs & Tree",
        5: "LineageOS Device Tree",
        6: "Kernel Tree, Defconfig & BootVec",
        7: "Recovery & Vendor Boot",
        8: "Git Repos & Local Manifests",
        9: "Brick Recovery & Relocking",
        10: "E2E Integrity & Anti-Cheating",
    }

    TIER_NAMES = {
        1: "Tier 1: Feature Coverage (Happy Path)",
        2: "Tier 2: Boundary & Corner Cases",
        3: "Tier 3: Cross-Feature Combinations",
        4: "Tier 4: Real-World Scenarios",
    }

    @classmethod
    def format(cls, records: List[TestRecord], total_time: float) -> str:
        passed = sum(1 for r in records if r.status == "PASS")
        failed = sum(1 for r in records if r.status == "FAIL")
        errors = sum(1 for r in records if r.status == "ERROR")
        skipped = sum(1 for r in records if r.status == "SKIP")
        total = len(records)

        lines = [
            "=" * 70,
            "Lenovo TB311FU LineageOS Bringup - E2E Test Suite Execution Report",
            "=" * 70,
            "[TIER BREAKDOWN]",
        ]

        # Tier breakdown
        for tier_num in [1, 2, 3, 4]:
            tier_records = [r for r in records if r.tier == tier_num]
            if not tier_records:
                continue
            t_pass = sum(1 for r in tier_records if r.status == "PASS")
            t_skip = sum(1 for r in tier_records if r.status == "SKIP")
            t_fail = sum(1 for r in tier_records if r.status in ("FAIL", "ERROR"))
            t_tot = len(tier_records)
            pct = ((t_pass + t_skip) / t_tot * 100.0) if t_tot > 0 else 0.0
            status_str = f"{t_pass:>2} PASS"
            if t_skip > 0:
                status_str += f", {t_skip:>2} SKIP"
            if t_fail > 0:
                status_str += f", {t_fail:>2} FAIL"
            lines.append(f"  {cls.TIER_NAMES[tier_num]:<42} : {status_str} / {t_tot:>2} [{pct:5.1f}%]")

        lines.append("-" * 70)
        lines.append("[FEATURE COVERAGE MATRIX]")

        # Feature breakdown
        for f_num in range(1, 11):
            f_records = [r for r in records if r.feature == f_num]
            f_pass = sum(1 for r in f_records if r.status == "PASS")
            f_skip = sum(1 for r in f_records if r.status == "SKIP")
            f_fail = sum(1 for r in f_records if r.status in ("FAIL", "ERROR"))
            f_tot = len(f_records)
            desc = f"Feature {f_num}: {cls.FEATURE_NAMES[f_num]}"
            if f_tot == 0:
                continue
            res_str = f"{f_pass:>2} PASS"
            if f_skip > 0:
                res_str += f", {f_skip:>2} SKIP"
            if f_fail > 0:
                res_str += f", {f_fail:>2} FAIL"
            lines.append(f"  {desc:<42} : {res_str} / {f_tot:>2}")

        lines.append("-" * 70)
        lines.append(f"Total Executed: {total} | Passed: {passed} | Failed: {failed} | Errors: {errors} | Skipped: {skipped}")
        lines.append(f"Execution Time: {total_time:.2f}s")
        if failed == 0 and errors == 0:
            lines.append("FINAL RESULT  : SUCCESS (Exit Code: 0)")
        else:
            lines.append(f"FINAL RESULT  : FAILED ({failed + errors} test(s) failed; Exit Code: 1)")

        # List failures/errors if any
        failures = [r for r in records if r.status in ("FAIL", "ERROR")]
        if failures:
            lines.append("=" * 70)
            lines.append("[FAILURE & ERROR DETAILS]")
            for f in failures:
                lines.append(f"\n--- [{f.status}] {f.test_id} ---")
                lines.append(f.message)

        lines.append("=" * 70)
        return "\n".join(lines)


class TapFormatter:
    @classmethod
    def format(cls, records: List[TestRecord]) -> str:
        lines = [
            "TAP version 13",
            f"1..{len(records)}"
        ]
        for idx, r in enumerate(records, 1):
            if r.status == "PASS":
                lines.append(f"ok {idx} - {r.test_id}")
            elif r.status == "SKIP":
                lines.append(f"ok {idx} - {r.test_id} # SKIP {r.message}")
            else:
                lines.append(f"not ok {idx} - {r.test_id}")
                lines.append("  ---")
                first_line = r.message.splitlines()[-1] if r.message else f"{r.status} occurred"
                lines.append(f"  message: {json.dumps(first_line)}")
                lines.append(f"  severity: {r.status.lower()}")
                lines.append("  ...")
        return "\n".join(lines)


class JsonFormatter:
    @classmethod
    def format(cls, records: List[TestRecord], total_time: float) -> str:
        passed = sum(1 for r in records if r.status == "PASS")
        failed = sum(1 for r in records if r.status == "FAIL")
        errors = sum(1 for r in records if r.status == "ERROR")
        skipped = sum(1 for r in records if r.status == "SKIP")
        output = {
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "total_executed": len(records),
            "passed": passed,
            "failed": failed,
            "errors": errors,
            "skipped": skipped,
            "duration_seconds": round(total_time, 3),
            "exit_code": 0 if (failed == 0 and errors == 0) else 1,
            "tests": [
                {
                    "test_id": r.test_id,
                    "tier": r.tier,
                    "feature": r.feature,
                    "status": r.status,
                    "duration": round(r.duration, 4),
                    "message": r.message if r.status != "PASS" else "",
                }
                for r in records
            ]
        }
        return json.dumps(output, indent=2)


class VerboseFormatter:
    @classmethod
    def format(cls, records: List[TestRecord], total_time: float) -> str:
        lines = []
        for r in records:
            status_tag = f"[{r.status}]"
            lines.append(f"{status_tag:<8} {r.test_id} ({r.duration:.3f}s)")
            if r.status == "SKIP" and r.message:
                lines.append(f"         Reason: {r.message}")
            elif r.status in ("FAIL", "ERROR") and r.message:
                lines.append(f"         Diagnostic: {r.message.splitlines()[-1]}")
        lines.append(f"\nCompleted in {total_time:.2f}s")
        return "\n".join(lines)


# ==============================================================================
# TEST LOADER & FILTERING
# ==============================================================================

def load_e2e_tests(
    tiers: Optional[List[int]] = None,
    feature: Optional[int] = None,
    pattern: Optional[str] = None
) -> unittest.TestSuite:
    """Discovers and filters tests matching tiers, feature, and glob pattern."""
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    tier_map = {
        1: "tests.e2e.test_tier1_feature_coverage",
        2: "tests.e2e.test_tier2_boundary_corner",
        3: "tests.e2e.test_tier3_cross_feature",
        4: "tests.e2e.test_tier4_scenarios",
    }

    selected_tiers = tiers if tiers else [1, 2, 3, 4]

    for t in selected_tiers:
        mod_name = tier_map.get(t)
        if not mod_name:
            continue
        try:
            mod_suite = loader.loadTestsFromName(mod_name)
        except Exception as e:
            print(f"[ERROR] Failed to load module {mod_name}: {e}", file=sys.stderr)
            continue

        # Recursively extract test cases
        for test in _extract_tests(mod_suite):
            # Feature filtering
            if feature is not None:
                record = TestRecord(test, "PASS")
                if record.feature != feature:
                    continue

            # Pattern filtering
            if pattern is not None:
                full_id = test.id()
                method_name = test._testMethodName
                if not (fnmatch.fnmatch(full_id, f"*{pattern}*") or fnmatch.fnmatch(method_name, f"*{pattern}*")):
                    continue

            suite.addTest(test)

    return suite


def _extract_tests(suite: Any) -> List[unittest.TestCase]:
    tests: List[unittest.TestCase] = []
    if isinstance(suite, unittest.TestCase):
        tests.append(suite)
    elif isinstance(suite, (unittest.TestSuite, list, tuple)):
        for item in suite:
            tests.extend(_extract_tests(item))
    return tests


# ==============================================================================
# CLI ENTRY POINT
# ==============================================================================

def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="E2E Test Runner for Lenovo TB311FU LineageOS Bringup",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "-t", "--tier",
        type=int,
        nargs="+",
        choices=[1, 2, 3, 4],
        help="Select one or more tiers to execute (e.g. --tier 1 or --tier 1 2)",
    )
    parser.add_argument(
        "-a", "--all",
        action="store_true",
        help="Execute all 4 tiers (active by default if no tier/feature specified)",
    )
    parser.add_argument(
        "-f", "--feature",
        type=int,
        choices=range(1, 11),
        help="Filter tests to a specific feature (Features 1 through 10)",
    )
    parser.add_argument(
        "--format",
        choices=["summary", "tap", "json", "verbose"],
        default="summary",
        help="Test execution output format",
    )
    parser.add_argument(
        "-x", "--failfast",
        action="store_true",
        help="Stop test execution immediately upon first failure",
    )
    parser.add_argument(
        "-p", "--pattern",
        type=str,
        help="Filter test methods or classes matching substring or glob pattern",
    )
    parser.add_argument(
        "--report",
        type=str,
        help="File path to save the output report",
    )
    parser.add_argument(
        "--workspace",
        type=str,
        default=str(WORKSPACE_ROOT),
        help="Workspace project root directory",
    )
    parser.add_argument(
        "--rom-dir",
        type=str,
        help="Optional override path for official stock ROM image directory",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Strict mode: treat pending milestone deliverables as failures rather than skips",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    try:
        args = parse_args(argv)
    except SystemExit as e:
        return 2 if e.code != 0 else 0

    if args.workspace:
        ws_path = Path(args.workspace)
        if not ws_path.is_dir():
            print(f"[ERROR] Specified workspace does not exist: {args.workspace}", file=sys.stderr)
            sys.exit(2)
        os.environ["WORKSPACE_ROOT"] = str(ws_path.resolve())

    if args.rom_dir:
        rom_path = Path(args.rom_dir)
        if not rom_path.is_dir():
            print(f"[ERROR] Specified stock ROM directory does not exist: {args.rom_dir}", file=sys.stderr)
            sys.exit(2)
        os.environ["STOCK_ROM_DIR"] = str(rom_path.resolve())

    if args.strict:
        os.environ["E2E_STRICT_MODE"] = "1"
    else:
        os.environ.setdefault("E2E_STRICT_MODE", "0")

    tiers = args.tier
    if not tiers and (args.all or not args.feature):
        tiers = [1, 2, 3, 4]

    suite = load_e2e_tests(tiers=tiers, feature=args.feature, pattern=args.pattern)

    if suite.countTestCases() == 0:
        print("[WARNING] No test cases matched the specified criteria.", file=sys.stderr)
        return 0

    result = E2ETestResult(failfast=args.failfast)
    start_time = time.perf_counter()
    suite.run(result)
    total_time = time.perf_counter() - start_time

    # Format output
    if args.format == "tap":
        formatted_output = TapFormatter.format(result.records)
    elif args.format == "json":
        formatted_output = JsonFormatter.format(result.records, total_time)
    elif args.format == "verbose":
        formatted_output = VerboseFormatter.format(result.records, total_time)
    else:
        formatted_output = SummaryFormatter.format(result.records, total_time)

    # Print report
    print(formatted_output)

    # Optionally write report to file
    if args.report:
        report_path = Path(args.report).resolve()
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(formatted_output, encoding="utf-8")
        print(f"\n[INFO] Report written to: {report_path}")

    # Exit code contract: 0 for all passed/skipped, 1 for any failure/error
    has_failures = any(r.status in ("FAIL", "ERROR") for r in result.records)
    return 1 if has_failures else 0


if __name__ == "__main__":
    sys.exit(main())
