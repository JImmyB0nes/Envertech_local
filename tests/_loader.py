"""Load integration modules directly so Home Assistant is not required.

The modules under test use relative imports internally (``from .power import``),
so they have to be loaded as members of a package rather than as loose files.
Registering ``envertech_inverter`` as a regular package with a path makes the
import system find its siblings, and registering the loaded module under the
bare name used by the tests keeps every test sharing one instance of each
module.
"""

from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path
from types import ModuleType

_PKG = Path(__file__).resolve().parents[1] / "custom_components" / "envertech_inverter"
_PKG_NAME = "envertech_inverter"


def _package() -> ModuleType:
    pkg = sys.modules.get(_PKG_NAME)
    if pkg is None:
        pkg = types.ModuleType(_PKG_NAME)
        pkg.__path__ = [str(_PKG)]
        sys.modules[_PKG_NAME] = pkg
    return pkg


def load(name: str) -> ModuleType:
    """Load ``custom_components/envertech_inverter/<name>.py`` as part of the package."""
    full_name = f"{_PKG_NAME}.{name}"
    cached = sys.modules.get(full_name)
    if cached is not None:
        return cached

    _package()
    spec = importlib.util.spec_from_file_location(full_name, _PKG / f"{name}.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[full_name] = module
    sys.modules[f"envertech_inverter_standalone_{name}"] = module
    spec.loader.exec_module(module)
    return module
