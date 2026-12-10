// Minimal Pyodide Node.js CLI runner (tools/pyodide-python): the one launcher of every Pyodide interpreter the build
// starts -- stubs, make test inside Pyodide and the host-driven tests' children, nanocct-tests. Unlike Pyodide's
// python_cli_entry.mjs, it lets CPython tear the modules down before nanobind's exit leak check (pyodide#6234, below),
// and it does NOT eagerly preload every *.so in site-packages/nanocct.libs/ on startup: Emscripten's dylink.0 $ORIGIN
// loader resolves only the shared libraries each script actually imports, cutting startup latency by ~3-4x on the
// full 45-toolkit wheel and strictly exercising lazy loading.
import { readdirSync, realpathSync, statSync } from "fs";
import { dirname } from "path";

const sysExecutable = process.env.PYODIDE_PYTHON_EXEC;
if (sysExecutable === undefined || sysExecutable === "") {
  console.error("PYODIDE_PYTHON_EXEC must point to a pyodide venv python");
  process.exit(2);
}

const pyodideDir = dirname(realpathSync(sysExecutable));
const { loadPyodide } = await import(`${pyodideDir}/pyodide.mjs`);

function fsInit(FS) {
  const skip = new Set(["dev", "lib", "proc"]);
  for (const dir of readdirSync("/")) {
    if (skip.has(dir) || dir.startsWith("$")) continue;
    try {
      if (statSync("/" + dir).isDirectory()) {
        FS.mkdirTree("/" + dir);
        FS.mount(FS.filesystems.NODEFS, { root: "/" + dir }, "/" + dir);
      }
    } catch {}
  }
}

let py;
try {
  py = await loadPyodide({
    args: process.argv.slice(2),
    _sysExecutable: sysExecutable,
    env: Object.assign(
      { PYTHONINSPECT: "", PYTHONEXECUTABLE: sysExecutable },
      process.env,
      { HOME: process.cwd() },
    ),
    fsInit,
  });
} catch (e) {
  if (e.constructor.name !== "ExitStatus") {
    throw e;
  }
  process.exit(e.status);
}
py.setStdout();
py.setStderr();

let rc = 0;
let finalized = false;
try {
  if (py._module.jspiSupported) {
    rc = await py._module.promisingRunMain();
  } else {
    rc = py._module._run_main();
  }
} catch (e) {
  if (e.constructor.name === "ExitStatus") {
    rc = e.status;
    finalized = true;
  } else {
    py._api.fatal_error(e);
  }
}

if (!finalized) {
  // Emulate CPython's _PyImport_Cleanup module-dict teardown before _Py_FinalizeEx() (pyodide#6234),
  // leaving real instance/keep_alive leak detection in nanobind's Py_AtExit handler intact.
  try {
    py.runPython(
      "def _cleanup():\n" +
      "    import gc, sys\n" +
      "    for _k, _m in list(sys.modules.items()):\n" +
      "        if (_k == '__main__' or _k.startswith('nanocct')) and _m is not None:\n" +
      "            _m.__dict__.clear()\n" +
      "    gc.collect()\n" +
      "_cleanup()\n",
    );
  } catch {
    // Best-effort — proceed to finalization even if cleanup fails.
  }
  try {
    if (py._module._Py_FinalizeEx() < 0 && rc === 0) {
      rc = 120;
    }
  } catch (e) {
    console.error("Error during interpreter finalization:");
    console.error(e);
    if (rc === 0) rc = 120;
  }
}
process.exit(rc);
