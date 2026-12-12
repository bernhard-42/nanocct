#!/usr/bin/env python3
"""Run build123d/nanocct-tests (occt-tests and build123d-tests) inside the Pyodide venv, as its Makefile runs them on
the other platforms: the GTests in one pytest, build123d through nanocct-tests' scripts/build123d_tests.py, and
build123d, checked out by nanocct-tests' build123d-source target, with what nanocct-tests installs for it -- build123d's
own requirements and development extra, and DUAL, read from nanocct-tests itself. What cannot be installed in Pyodide
differs, and nothing else: lib3mf (and py-lib3mf) is replaced by lib3mf-OCP.wasm, and vtk has no WebAssembly wheel
(build123d's VTK tests skip themselves without it).

Usage:
    .venv-wasm/bin/python tools/run_wasm_nanocct_tests.py <path-to-nanocct-tests> [--only occt|build123d]

Expects `make PLATFORM=wasm test` to have created `.venv-pyodide-test` with the repaired
pyemscripten nanocct wheel installed.
"""
from __future__ import annotations

import argparse
import io
import shlex
import subprocess
import sys
import tempfile
import tomllib
import urllib.request
import zipfile
from pathlib import Path

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

ROOT = Path(__file__).resolve().parents[1]
PYODIDE_VENV = ROOT / ".venv-pyodide-test"
PYODIDE_PY = PYODIDE_VENV / "bin" / "python"
PYODIDE_PIP = PYODIDE_VENV / "bin" / "pip"
# Every Pyodide interpreter starts through this launcher (tools/pyodide_exec.mjs); PYODIDE_PYTHON_EXEC names the venv's
# interpreter it runs.
LAUNCHER = ROOT / "tools" / "pyodide-python"

# The requirements of build123d's that have no WebAssembly wheel, and what stands in for them.
NO_WASM_WHEEL = {canonicalize_name(n) for n in ("lib3mf", "py-lib3mf", "vtk")}
WASM_REPLACEMENTS = ["lib3mf-OCP.wasm"]    # the cp314-pyemscripten_2026_0_wasm32 wheel of lib3mf, no OCP dependency

# Deselected build123d tests on PyEmscripten Wasm:
# - isolated_between_threads: 2 ThreadPoolExecutor tests in test_build_scope.py (Pyodide has no pthreads).
BUILD123D_DESELECT = "not isolated_between_threads"


def load_wasm_env() -> dict[str, str]:
    """Source deps/wasm-env.sh in bash and return the resulting environment dict, with the launcher's interpreter."""
    wasm_env = ROOT / "deps" / "wasm-env.sh"
    out = subprocess.check_output(
        ["bash", "-c", f'set -euo pipefail; source "{wasm_env}" >/dev/null && env -0']
    )
    env: dict[str, str] = {}
    for entry in out.split(b"\0"):
        if entry == b"" or b"=" not in entry:
            continue
        k, v = entry.split(b"=", 1)
        env[k.decode("utf-8", errors="surrogateescape")] = v.decode("utf-8", errors="surrogateescape")
    env["PYODIDE_PYTHON_EXEC"] = str(PYODIDE_PY)
    return env


def make_variable(tests_repo: Path, name: str) -> list[str]:
    """A variable of nanocct-tests' Makefile, split into its words (a makefile on stdin prints it; GNU Make 3.81, the
    one macOS ships, has no --eval)."""
    out = subprocess.run(["make", "-s", "--no-print-directory", "-f", "Makefile", "-f", "-", "print-var"],
                         input=f"print-var:\n\t@echo $({name})\n", cwd=tests_repo, capture_output=True, text=True,
                         check=True).stdout
    return shlex.split(out)


def build123d_pyproject(tests_repo: Path) -> dict:
    """build123d's pyproject.toml, in the checkout nanocct-tests made."""
    return tomllib.loads((tests_repo / "sources" / "build123d" / "pyproject.toml").read_text())


def build123d_requirements(tests_repo: Path) -> list[str]:
    """build123d's requirements and development extra, as `-e "sources/build123d[development]"` installs them on the
    other platforms, without those that have no WebAssembly wheel and with their replacements."""
    project = build123d_pyproject(tests_repo)["project"]
    requirements = [*project["dependencies"], *project["optional-dependencies"]["development"]]
    kept = [r for r in requirements if canonicalize_name(Requirement(r).name) not in NO_WASM_WHEEL]
    return [*kept, *WASM_REPLACEMENTS]


def run_occt_tests(tests_repo: Path, env: dict[str, str]) -> None:
    """OCCT's GTests translated to Python: `pytest tests`, as nanocct-tests' occt-tests target."""
    print("=== nanocct-tests: occt-tests (Pyodide Wasm) ===", flush=True)
    subprocess.run([str(LAUNCHER), "-m", "pytest", "tests"], cwd=tests_repo, env=env, check=True)


def prepare_build123d(tests_repo: Path, env: dict[str, str]) -> Path:
    """Check out build123d (nanocct-tests' build123d-source target) and install it, with nanocct-tests' requirements,
    into .venv-pyodide-test."""
    print("=== nanocct-tests: preparing build123d for Pyodide Wasm ===", flush=True)
    subprocess.run(["make", "-C", str(tests_repo), "build123d-source"], env=env, check=True)
    dual = make_variable(tests_repo, "DUAL")
    b3d_dir = tests_repo / "sources" / "build123d"
    # build123d's build requirements first (setuptools_scm among them, which takes the version from the checkout's
    # git tags): Pyodide's pip builds build123d without build isolation. That pip runs in the host Python
    # (pyodide-build's venv), so the build backend can run git.
    build_requires = build123d_pyproject(tests_repo)["build-system"]["requires"]
    subprocess.run([str(PYODIDE_PIP), "install", "-q", *build_requires], env=env, check=True)
    subprocess.run(
        [str(PYODIDE_PIP), "install", "-q", "--no-build-isolation", *dual,
         *build123d_requirements(tests_repo), "pytest"],
        env=env,
        check=True,
    )
    # build123d's own requirements are installed above, lib3mf replaced
    subprocess.run([str(PYODIDE_PIP), "install", "-q", "--no-deps", "--no-build-isolation", "-e", str(b3d_dir)],
                   env=env, check=True)
    subprocess.run(
        [
            str(LAUNCHER),
            "-c",
            'import importlib.util, sys; sys.exit("OCP is importable" if importlib.util.find_spec("OCP") is not None else 0)',
        ],
        env=env,
        check=True,
    )
    return b3d_dir


def prefetch_step_files() -> None:
    """Pre-fetch the 2 STEP files used by tests/test_importers.py into host tempdir (shared via NODEFS)."""
    tmp = Path(tempfile.gettempdir())

    def fetch(url: str) -> bytes:
        req = urllib.request.Request(url, headers={"User-Agent": "build123d test suite"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            return resp.read()

    stp1 = tmp / "as1-oc-214.stp"
    if not stp1.exists():
        stp1.write_bytes(
            fetch("https://raw.githubusercontent.com/tpaviot/pythonocc-demos/master/assets/models/as1-oc-214.stp")
        )
    stp2 = tmp / "NIST-PMI-STEP-Files" / "nist_ctc_02_asme1_ap242-e2.stp"
    if not stp2.exists():
        stp2.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(
            io.BytesIO(fetch("https://www.nist.gov/system/files/documents/noindex/2024/06/19/NIST-PMI-STEP-Files.zip"))
        ) as zf:
            stp2.write_bytes(zf.read("NIST-PMI-STEP-Files/nist_ctc_02_asme1_ap242-e2.stp"))


def run_build123d_tests(tests_repo: Path, env: dict[str, str], mode: str) -> None:
    """build123d's suite through nanocct-tests' own scripts/build123d_tests.py, as its build123d-tests target runs it
    with BUILD123D_MODE=mode (the parallel groups, the benchmarks after them, the deselects), with this launcher as the
    interpreter and, for every group, the subprocess shim (Pyodide cannot start a process) and the deselects above."""
    prepare_build123d(tests_repo, env)
    prefetch_step_files()
    print(f"=== nanocct-tests: build123d-tests (Pyodide Wasm, BUILD123D_MODE={mode}) ===", flush=True)
    b3d_env = {**env, "PYTHONPATH": str(ROOT / "tools")}       # tools/wasm_subprocess_shim.py
    subprocess.run(
        [sys.executable, str(tests_repo / "scripts" / "build123d_tests.py"), "--python", str(LAUNCHER),
         "--mode", mode, "--", "-p", "wasm_subprocess_shim", "-k", BUILD123D_DESELECT],
        cwd=tests_repo,
        env=b3d_env,
        check=True,
    )


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tests_repo", type=Path, help="Path to cloned build123d/nanocct-tests repository")
    parser.add_argument("--only", choices=("occt", "build123d"), help="Run only one third-party suite")
    parser.add_argument("--build123d-mode", choices=("release", "dev"), default="release",
                        help="nanocct-tests' BUILD123D_MODE: release runs all of build123d's tests, dev the fast subset")
    args = parser.parse_args(argv)

    if not PYODIDE_PY.is_file():
        raise SystemExit(f"Pyodide test venv not found at {PYODIDE_VENV} -- run 'make PLATFORM=wasm test' first")

    env = load_wasm_env()
    tests_repo = args.tests_repo.resolve()
    if args.only is None or args.only == "occt":
        run_occt_tests(tests_repo, env)
    if args.only is None or args.only == "build123d":
        run_build123d_tests(tests_repo, env, args.build123d_mode)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
