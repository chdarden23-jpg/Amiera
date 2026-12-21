"""Isolated Rumination acoustic engine registration."""
import importlib.util
import sys
from pathlib import Path

def install(app, storage, membership):
    name = "aneira_rumination_acoustic_router"
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name("3_backend_router.py"))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    module.install(app, storage, membership)
