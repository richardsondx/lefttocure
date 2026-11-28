"""Stdlib fallback runner for the Stage 1 tests.

Use pytest when it is installed: python -m pytest tests -q
Use this runner when pytest is not available: python run_tests.py
It imports the same test functions and runs each one, no network.
"""
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent / "tests"))

import test_linter  # noqa: E402


def main():
    names = [n for n in dir(test_linter) if n.startswith("test_")]
    passed = 0
    failed = []
    for name in sorted(names):
        try:
            getattr(test_linter, name)()
            passed += 1
            print(f"PASS {name}")
        except Exception:
            failed.append(name)
            print(f"FAIL {name}")
            traceback.print_exc()
    print(f"{passed} passed, {len(failed)} failed, {len(names)} total")
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
