"""Prove the suite catches real regressions: run it once per injected fault and report
which tests failed. A fault that no test catches is a coverage gap. Exits 1 on any gap."""
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.faults import KNOWN_FAULTS  # noqa: E402

SUITES = ["tests/unit", "tests/api", "tests/db"]


def run(fault: str) -> list[str]:
    result = subprocess.run(
        [sys.executable, "-m", "pytest", *SUITES, "-q", "-p", "no:cacheprovider", "-n", "auto"],
        env=os.environ | {"HIRELOOP_FAULTS": fault}, capture_output=True, text=True,
    )
    return sorted(set(re.findall(r"^FAILED (\S+)", result.stdout, re.M)))


def main() -> None:
    gaps, results = [], []
    print(f"{'Injected fault':<24} {'Caught by':>9}  Description")
    print("-" * 80)
    for fault, description in KNOWN_FAULTS.items():
        failed = run(fault)
        print(f"{fault:<24} {len(failed):>4} tests  {description}")
        for test in failed[:3]:
            print(f"{'':<31}- {test}")
        results.append({"fault": fault, "description": description, "caught_by": len(failed)})
        if not failed:
            gaps.append(fault)
    print("-" * 80)
    caught = len(KNOWN_FAULTS) - len(gaps)
    print(f"Fault detection: {caught}/{len(KNOWN_FAULTS)} injected bugs caught")
    # Read by the admin dashboard (GET /api/admin/stats).
    reports = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "reports")
    os.makedirs(reports, exist_ok=True)
    with open(os.path.join(reports, "faults.json"), "w") as f:
        json.dump({"caught": caught, "total": len(KNOWN_FAULTS), "faults": results,
                   "finished_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}, f, indent=2)
    sys.exit(1 if gaps else 0)


if __name__ == "__main__":
    main()
