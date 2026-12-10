"""Pytest plugin for running build123d's example-subprocess tests inside Pyodide Wasm.

build123d's test_examples.py, test_docs_examples.py, and test_example_modes.py invoke
`subprocess.run([sys.executable, "-c", code, *args], ...)`. Emscripten cannot fork/exec,
so this plugin executes those `-c` snippets in-process with isolated cwd, sys.argv,
sys.path, stdout/stderr capture, and viewer-mock cleanup.
"""
from __future__ import annotations

import contextlib
import gc
import io
import os
import subprocess
import sys
import tempfile
import traceback

_ORIG_RUN = subprocess.run
_MOCK_KEYS = ("ocp_viewer", "ocp_vscode", "tcv_screenshots")
_TMP_ROOT = os.path.realpath(tempfile.gettempdir())


def _wasm_run(cmd, *args, **kwargs):
    if not (
        isinstance(cmd, (list, tuple))
        and len(cmd) >= 3
        and cmd[0] == sys.executable
        and cmd[1] == "-c"
    ):
        return _ORIG_RUN(cmd, *args, **kwargs)

    code = cmd[2]
    cwd = kwargs.get("cwd")
    # subprocess.run switches to text mode on any of these (subprocess.Popen: text_mode)
    text = (
        kwargs.get("text") is True
        or kwargs.get("universal_newlines") is True
        or kwargs.get("encoding") is not None
        or kwargs.get("errors") is not None
    )

    old_cwd = os.getcwd()
    old_argv = sys.argv[:]
    old_path = sys.path[:]
    old_mocks = {k: sys.modules.get(k) for k in _MOCK_KEYS}
    before_mods = set(sys.modules)
    out = io.StringIO()
    err = io.StringIO()
    ns: dict[str, object] = {"__name__": "__main__"}
    rc = 0

    try:
        sys.argv = ["-c", *cmd[3:]]
        if cwd is not None:
            os.chdir(cwd)
        if "" not in sys.path[:1]:
            sys.path.insert(0, "")
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            exec(compile(code, "<string>", "exec"), ns)
    except SystemExit as exc:
        rc = exc.code if isinstance(exc.code, int) else (0 if exc.code is None else 1)
    except BaseException:
        traceback.print_exc(file=err)
        rc = 1
    finally:
        ns.clear()
        os.chdir(old_cwd)
        sys.argv[:] = old_argv
        sys.path[:] = old_path
        for key, prev in old_mocks.items():
            if prev is None:
                sys.modules.pop(key, None)
            else:
                sys.modules[key] = prev
        for name in list(set(sys.modules) - before_mods):
            mod = sys.modules.get(name)
            mod_file = getattr(mod, "__file__", None)
            if isinstance(mod_file, str):
                rp = os.path.realpath(mod_file)
                if rp.startswith(_TMP_ROOT) or "/examples/" in rp or "/docs/" in rp:
                    sys.modules.pop(name, None)
        gc.collect()

    stdout_val: str | bytes = out.getvalue() if text else out.getvalue().encode("utf-8")
    stderr_val: str | bytes = err.getvalue() if text else err.getvalue().encode("utf-8")
    if kwargs.get("check") and rc != 0:
        raise subprocess.CalledProcessError(rc, cmd, output=stdout_val, stderr=stderr_val)
    return subprocess.CompletedProcess(cmd, rc, stdout=stdout_val, stderr=stderr_val)


def pytest_configure(config):
    if sys.platform == "emscripten":
        subprocess.run = _wasm_run
