"""Run pytest in a child interpreter and fail when nanobind reports leaked objects at the child's exit.

nanobind prints `nanobind: leaked N instances!` (and types, functions) to stderr when the interpreter shuts down with
objects it created still alive -- after pytest has reported, so no test can see it. A leak there is a reference cycle no
garbage collector sees, or a C++ object keeping a Python one past the end (Binding-Rules.md R-KEPT); the suite has none, and this
keeps it that way. Usage: python tools/pytest_leakcheck.py <pytest arguments>. Exit code: pytest's, or 1 on a leak report
after a passing run.
"""
from __future__ import annotations

import subprocess
import sys

MARK = b"nanobind: leaked"

_RUNNER = (
    "import gc, sys, pytest\n"
    "rc = pytest.main(sys.argv[1:])\n"
    "if sys.platform == 'emscripten':\n"
    "    # Pyodide's Node.js CLI runner (python_cli_entry.mjs) calls sys.modules.clear() before\n"
    "    # _Py_FinalizeEx() (pyodide#6234), bypassing CPython's normal module-dict teardown so\n"
    "    # module<->type cycles stay alive until after nanobind's Py_AtExit leak check. Clearing\n"
    "    # nanocct module dicts here emulates _PyImport_Cleanup while keeping real leak detection intact.\n"
    "    for _k, _m in list(sys.modules.items()):\n"
    "        if _k.startswith('nanocct') and _m is not None:\n"
    "            _m.__dict__.clear()\n"
    "    gc.collect()\n"
    "raise SystemExit(rc)\n"
)


def main(argv: list[str]) -> int:
    python = sys.executable
    if len(argv) >= 2 and argv[0] == "--python":
        python, argv = argv[1], argv[2:]
    child = subprocess.Popen([python, "-c", _RUNNER, *argv], stderr=subprocess.PIPE)
    assert child.stderr is not None
    leaked = False
    for line in child.stderr:                      # passed through as it comes, so a long run still shows its progress
        sys.stderr.buffer.write(line)
        sys.stderr.buffer.flush()
        leaked = leaked or MARK in line
    rc = child.wait()
    if leaked:
        sys.stderr.write("pytest_leakcheck: nanobind reported leaked objects at interpreter exit (see above)\n")
        return rc if rc != 0 else 1
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
