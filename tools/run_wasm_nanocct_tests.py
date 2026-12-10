#!/usr/bin/env python3
"""Run bernhard-42/nanocct-tests (occt-tests and build123d-tests) inside the Pyodide Wasm venv.

Usage:
    .venv-wasm/bin/python tools/run_wasm_nanocct_tests.py <path-to-nanocct-tests> [--only occt|build123d]

Expects `make PLATFORM=wasm test` to have created `.venv-pyodide-test` with the repaired
pyemscripten nanocct wheel installed.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import io
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYODIDE_VENV = ROOT / ".venv-pyodide-test"
PYODIDE_PY = PYODIDE_VENV / "bin" / "python"
PYODIDE_PIP = PYODIDE_VENV / "bin" / "pip"
PYODIDE_FAST_PY = ROOT / "tools" / "pyodide-python"

# lib3mf-OCP.wasm provides the cp314-cp314-pyemscripten_2026_0_wasm32 wheel for lib3mf with zero OCP dependency.
BUILD123D_DEPS = [
    "lib3mf-OCP.wasm",
    "typing-extensions",
    "numpy",
    "scipy",
    "svgpathtools",
    "anytree",
    "ezdxf",
    "fonttools",
    "ipython",
    "svgelements",
    "trianglesolver",
    "webcolors~=24.8.0",
    "requests",
    "bd_materials>=0.2.5",
    "threejs-materials>=1.2.1,<1.3.0",
    "ocp-viewer-core[cli]>=1.2.0,<1.3.0",
    "pytest-benchmark",
    "setuptools",
    "wheel",
]

# Deselected build123d tests on PyEmscripten Wasm:
# - isolated_between_threads: 2 ThreadPoolExecutor tests in test_build_scope.py (Pyodide has no pthreads).
# - test_double_tangent_arc: upstream build123d bug in Edge.common_plane() (src/build123d/topology/one_d.py:1125
#   `points = list(set(points))`) where 32-bit wasm32 tuple hash order flips coplane.z_dir, swapping Keep.TOP /
#   Keep.BOTTOM in DoubleTangentArc.
BUILD123D_DESELECT = "not isolated_between_threads and not test_double_tangent_arc"


def load_wasm_env() -> dict[str, str]:
    """Source deps/wasm-env.sh in bash and return the resulting environment dict."""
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
    return env


def run_occt_tests(tests_repo: Path, env: dict[str, str]) -> None:
    """Run OCCT's Python-translated GTests inside Pyodide with nanobind leak checking."""
    print("=== nanocct-tests: occt-tests (Pyodide Wasm) ===", flush=True)
    subprocess.run(
        [
            sys.executable,
            str(ROOT / "tools" / "pytest_leakcheck.py"),
            "--python",
            str(PYODIDE_PY),
            "tests",
        ],
        cwd=tests_repo,
        env=env,
        check=True,
    )


def prepare_build123d(tests_repo: Path, env: dict[str, str]) -> Path:
    """Patch build123d + its dual-binding ports and install them into .venv-pyodide-test."""
    print("=== nanocct-tests: preparing build123d for Pyodide Wasm ===", flush=True)
    subprocess.run(
        ["make", "-C", str(tests_repo), "sources/build123d/.patched", "sources/ports/.patched"],
        env=env,
        check=True,
    )
    subprocess.run(
        [str(PYODIDE_PIP), "install", "-q", *BUILD123D_DEPS],
        env=env,
        check=True,
    )
    ports_dir = tests_repo / "sources" / "ports"
    ocpsvg_dirs = sorted(ports_dir.glob("ocpsvg-*"))
    ocp_gordon_dirs = sorted(ports_dir.glob("ocp_gordon-*"))
    b3d_dir = tests_repo / "sources" / "build123d"
    if len(ocpsvg_dirs) == 0 or len(ocp_gordon_dirs) == 0:
        raise RuntimeError(f"Expected patched ocpsvg/ocp_gordon under {ports_dir}")

    subprocess.run(
        [
            str(PYODIDE_PIP),
            "install",
            "-q",
            "--no-deps",
            "--no-build-isolation",
            *(str(p) for p in ocpsvg_dirs),
            *(str(p) for p in ocp_gordon_dirs),
            "-e",
            str(b3d_dir),
        ],
        env=env,
        check=True,
    )
    subprocess.run(
        [
            str(PYODIDE_PY),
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


def _collect_docs_nodeids(b3d_dir: Path, env: dict[str, str]) -> list[str]:
    proc = subprocess.run(
        [
            str(PYODIDE_FAST_PY),
            "-m",
            "pytest",
            "-c",
            "pyproject.toml",
            "-p",
            "no:cacheprovider",
            "--collect-only",
            "-q",
            "tests/test_docs_examples.py",
        ],
        cwd=b3d_dir,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    return [line.strip() for line in proc.stdout.splitlines() if line.strip().startswith("tests/test_docs_examples.py::")]


def run_build123d_tests(tests_repo: Path, env: dict[str, str]) -> None:
    """Run build123d's test suite inside Pyodide, sharded across up to 4 workers."""
    b3d_dir = prepare_build123d(tests_repo, env)
    prefetch_step_files()

    print("=== nanocct-tests: build123d-tests (Pyodide Wasm) ===", flush=True)
    # Run via tools/pyodide-python (pyodide_exec.mjs) rather than Pyodide's default python_cli_entry.mjs:
    # python_cli_entry.mjs calls sys.modules.clear() before _Py_FinalizeEx() (pyodide#6234), which bypasses
    # CPython's _PyImport_Cleanup() and leaves nanocct/build123d/copyreg dicts alive past nanobind's Py_AtExit
    # leak check on rc=0 exits. pyodide_exec.mjs lets CPython finalize normally (keeping real leak detection
    # intact) and avoids eagerly preloading all 46 nanocct.libs/*.so on every shard startup.
    b3d_env = {**env, "PYTHONPATH": str(ROOT / "tools"), "PYODIDE_PYTHON_EXEC": str(PYODIDE_PY)}
    base_args = [
        str(PYODIDE_FAST_PY),
        "-m",
        "pytest",
        "-c",
        "pyproject.toml",
        "-p",
        "wasm_subprocess_shim",
        "-p",
        "no:cacheprovider",
        "-rs",
        "--benchmark-disable",
        "-k",
        BUILD123D_DESELECT,
    ]

    cpus = os.cpu_count()                 # None when it cannot be determined
    workers = min(4, 1 if cpus is None else cpus)
    if workers < 2:
        subprocess.run(base_args, cwd=b3d_dir, env=b3d_env, check=True)
        return

    docs_nodeids = _collect_docs_nodeids(b3d_dir, b3d_env)
    n_doc_shards = workers - 1
    if len(docs_nodeids) < n_doc_shards:
        subprocess.run(base_args, cwd=b3d_dir, env=b3d_env, check=True)
        return

    shards: list[tuple[str, list[str]]] = [
        ("core + examples", [*base_args, "--ignore=tests/test_docs_examples.py"]),
    ]
    for i in range(n_doc_shards):
        subset = docs_nodeids[i::n_doc_shards]
        shards.append((f"docs-examples {i + 1}/{n_doc_shards} ({len(subset)} tests)", [*base_args, *subset]))

    basetemp_root = Path(tempfile.mkdtemp(prefix="nanocct-b3d-shards-"))
    print_lock = threading.Lock()
    failed = False

    def run_shard(idx: int, label: str, cmd: list[str]) -> int:
        shard_cmd = [*cmd, f"--basetemp={basetemp_root / f'shard-{idx}'}"]
        with print_lock:
            print(f"[build123d] starting shard {idx + 1}/{len(shards)}: {label}", flush=True)
        t0 = time.monotonic()
        proc = subprocess.run(
            shard_cmd,
            cwd=b3d_dir,
            env=b3d_env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            check=False,
        )
        elapsed = time.monotonic() - t0
        with print_lock:
            print(f"\n=== build123d shard: {label} (rc={proc.returncode}, {elapsed:.1f}s) ===", flush=True)
            sys.stdout.write(proc.stdout)
            sys.stdout.flush()
        return proc.returncode

    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=len(shards)) as pool:
            futures = [pool.submit(run_shard, i, label, cmd) for i, (label, cmd) in enumerate(shards)]
            for fut in concurrent.futures.as_completed(futures):
                if fut.result() != 0:
                    failed = True
    finally:
        shutil.rmtree(basetemp_root, ignore_errors=True)

    if failed:
        raise SystemExit(1)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tests_repo", type=Path, help="Path to cloned bernhard-42/nanocct-tests repository")
    parser.add_argument("--only", choices=("occt", "build123d"), help="Run only one third-party suite")
    args = parser.parse_args(argv)

    if not PYODIDE_PY.is_file():
        raise SystemExit(f"Pyodide test venv not found at {PYODIDE_VENV} -- run 'make PLATFORM=wasm test' first")

    env = load_wasm_env()
    tests_repo = args.tests_repo.resolve()
    if args.only in (None, "occt"):
        run_occt_tests(tests_repo, env)
    if args.only in (None, "build123d"):
        run_build123d_tests(tests_repo, env)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
