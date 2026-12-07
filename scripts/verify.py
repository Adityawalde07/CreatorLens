"""Cross-platform CreatorLens AI verification suite (invoked by `make verify` and `scripts/verify.sh`)."""

from __future__ import annotations

import pathlib
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def find_python() -> str:
    for candidate in (
        ROOT / "backend" / ".venv" / "Scripts" / "python.exe",
        ROOT / "backend" / ".venv" / "bin" / "python",
    ):
        if candidate.exists():
            return str(candidate)
    return sys.executable


def run_step(label: str, cmd: list[str], cwd: pathlib.Path | None = None) -> None:
    print(f"\n==> {label}")
    res = subprocess.run(cmd, cwd=str(cwd or ROOT), check=False)
    if res.returncode != 0:
        print(f"FAILED: {label} (exit code {res.returncode})")
        raise SystemExit(res.returncode)


def main() -> int:
    py = find_python()
    npm_cmd = "npm.cmd" if sys.platform.startswith("win") else "npm"

    run_step("1/6 Check environment docs consistency", [py, "scripts/check_env_docs.py"])
    run_step("2/6 Backend ruff check", [py, "-m", "ruff", "check", "."], cwd=ROOT / "backend")
    run_step(
        "2b/6 Backend ruff format check",
        [py, "-m", "ruff", "format", "--check", "."],
        cwd=ROOT / "backend",
    )
    run_step("2c/6 Backend mypy type check", [py, "-m", "mypy", "app"], cwd=ROOT / "backend")
    run_step("2d/6 Backend pytest suite", [py, "-m", "pytest", "-q"], cwd=ROOT / "backend")

    run_step("3a/6 Frontend lint", [npm_cmd, "run", "lint"], cwd=ROOT / "frontend")
    run_step("3b/6 Frontend tests", [npm_cmd, "test"], cwd=ROOT / "frontend")
    run_step("3c/6 Frontend production build", [npm_cmd, "run", "build"], cwd=ROOT / "frontend")

    run_step("4/6 Check OpenAPI schema endpoints", [py, "scripts/check_openapi.py"])
    run_step("5/6 Check frontend API calls against backend", [py, "scripts/check_frontend_api.py"])

    print("\n==> 6/6 Check Docker Compose configuration")
    if shutil.which("docker"):
        run_step("Docker Compose config", ["docker", "compose", "config"])
    else:
        print("WARN: docker not installed on host; skipping docker compose check (see docs/KNOWN_GAPS.md).")

    print("\n=== ALL VERIFICATION CHECKS PASSED ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
