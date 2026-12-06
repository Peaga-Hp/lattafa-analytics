"""Check the local environment: Python version, pinned packages and the generator config.

Run with `make check`. Exits with code 1 when something is missing or out of pin.
"""

from __future__ import annotations

import sys
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MIN_PYTHON = (3, 12)
REQUIREMENTS = ("requirements.txt", "requirements-ml.txt")
EXPECTED_SKUS = 40


def read_pins(requirements: Path) -> dict[str, str]:
    """Return {package: version} from the 'name==version' lines of a requirements file."""
    pins: dict[str, str] = {}
    for raw in requirements.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if "==" in line:
            name, version = line.split("==", 1)
            pins[name.split("[", 1)[0].strip()] = version.strip()
    return pins


def check_packages(problems: list[str]) -> None:
    for file_name in REQUIREMENTS:
        print(f"\n{file_name}")
        for name, expected in read_pins(ROOT / file_name).items():
            try:
                installed = metadata.version(name)
            except metadata.PackageNotFoundError:
                print(f"  {name:<16} missing")
                problems.append(f"{name} is not installed ({file_name})")
                continue
            ok = installed == expected
            print(f"  {name:<16} {installed:<10} {'ok' if ok else 'expected ' + expected}")
            if not ok:
                problems.append(f"{name} {installed} differs from pin {expected}")


def check_config(problems: list[str]) -> None:
    import yaml  # installed by requirements.txt

    config = yaml.safe_load((ROOT / "generator" / "config.yaml").read_text(encoding="utf-8"))
    products = config["b2c"]["products"]
    period = config["meta"]["period"]
    print(f"\ngenerator/config.yaml: {len(products)} SKUs, period {period['start']} to {period['end']}")
    if len(products) != EXPECTED_SKUS:
        problems.append(f"config has {len(products)} SKUs, expected {EXPECTED_SKUS}")


def main() -> int:
    problems: list[str] = []
    print(f"Python {sys.version.split()[0]}")
    if sys.version_info < MIN_PYTHON:
        problems.append(f"Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]} or newer is required")

    check_packages(problems)
    check_config(problems)

    env_file = ROOT / ".env"
    print(".env: found" if env_file.exists() else ".env: not created yet (needed from step 1.1)")

    if problems:
        print("\nProblems:")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    print("\nEnvironment OK.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
