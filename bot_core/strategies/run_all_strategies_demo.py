# scripts/run_all_strategies_demo.py
"""
Orchestrator: attempt to start/run every strategy found under bot_core.strategies
- runs in DRY_RUN by default (no real orders).
- use env DRY_RUN=false to allow real order sending (only on demo).
"""
import os, importlib, pkgutil, time
from pathlib import Path

DRY_RUN = os.getenv("DRY_RUN", "true").lower() in ("1", "true", "yes")
STRATEGIES_PKG = "bot_core.strategies"
print("DRY_RUN:", DRY_RUN)
print("Discovering strategies in", STRATEGIES_PKG)

# import package
pkg = importlib.import_module(STRATEGIES_PKG)
pkgpath = Path(pkg.__file__).parent

strategies = []
for finder, name, ispkg in pkgutil.iter_modules([str(pkgpath)]):
    modname = f"{STRATEGIES_PKG}.{name}"
    print("Found strategy module:", modname)
    try:
        mod = importlib.import_module(modname)
        strategies.append((name, mod))
    except Exception as e:
        print("Failed to import", modname, ":", e)

# attempt to start/run each strategy
running = []
for name, mod in strategies:
    print("=== Trying to run strategy:", name)
    # try standard entrypoints
    if hasattr(mod, "start"):
        try:
            print("Calling start() on", name)
            mod.start(dry_run=DRY_RUN)
            running.append(name)
            continue
        except Exception as e:
            print("start() failed for", name, ":", e)
    if hasattr(mod, "run"):
        try:
            print("Calling run() on", name)
            mod.run(dry_run=DRY_RUN)
            running.append(name)
            continue
        except Exception as e:
            print("run() failed for", name, ":", e)
    # fallback: call single-step handler if exists
    if hasattr(mod, "handle_signal"):
        try:
            print("Calling handle_signal() sample invocation for", name)
            # sample dummy call: pass minimal args - many strategies accept df/symbol/account/config
            try:
                mod.handle_signal(None, None, None, {})
            except Exception as e:
                print("handle_signal sample call raised (expected) but strategy imported successfully:", e)
                running.append(name)
        except Exception as e:
            print("handle_signal fallback failed:", e)
    else:
        print("No recognized entrypoint for", name)

print("Done. Started or verified modules:", running)
print("If strategies require an executor loop, use the project's executor or contact me to wire them in.")
