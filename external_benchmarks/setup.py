"""Install the isolated runner environment; optionally copy skills for legacy Kilo."""

from __future__ import annotations

import argparse
import shutil
import subprocess
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--legacy-kilo", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if not shutil.which("uv"):
        parser.error("Install uv first: https://docs.astral.sh/uv/getting-started/installation/")
    environment = root / ".venv-qa"
    if not environment.exists():
        subprocess.run(["uv", "venv", str(environment), "--python", "3.12"], check=True)
    subprocess.run(
        [
            "uv",
            "pip",
            "install",
            "--python",
            str(environment / "bin" / "python"),
            "-r",
            str(root / "external_benchmarks" / "requirements.txt"),
        ],
        check=True,
    )
    if args.legacy_kilo:
        for name in ("run-testgeneval", "run-swt-bench", "run-terminal-bench"):
            source = root / ".agents" / "skills" / name
            target = root / ".kilocode" / "skills" / name
            if target.exists():
                if (target / "SKILL.md").read_bytes() != (source / "SKILL.md").read_bytes():
                    parser.error(f"Existing skill differs; refusing to overwrite: {target}")
            else:
                shutil.copytree(source, target)
    print("Ready. In Kilo: use run-testgeneval / run-swt-bench / run-terminal-bench.")


if __name__ == "__main__":
    main()
