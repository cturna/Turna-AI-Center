"""Run offline self-tests without credentials, GPUs, models or cloud calls."""
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
SCRIPTS = (
    "tools/gpu_inventory.py",
    "server/gpu_scheduler.py",
    "server/ollama_instances.py",
    "server/connection_doctor.py",
    "server/model_benchmark.py",
    "server/portal/engineering_calc.py",
    "orchestrator/orchestrator.py",
    "orchestrator/runner.py",
)

def main():
    for path in SCRIPTS:
        subprocess.run([sys.executable, str(ROOT / path), "--self-test"],
                       cwd=ROOT, timeout=60, check=True)
    for folder, test in (
        ("server/portal", "test_adaptive_router"),
        ("server/validation", "test_scheduler_numerical"),
    ):
        subprocess.run([sys.executable, "-m", "unittest", "-v", test],
                       cwd=ROOT / folder, timeout=60, check=True)
    print("PASS: all ten offline test groups")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
