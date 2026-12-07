"""Test bootstrap.

Lets the pure-logic modules (helpers, const, api) be imported WITHOUT a running
Home Assistant install by registering a stub package object for
``custom_components.aqlc`` so its HA-dependent ``__init__.py`` is never executed.
"""

from __future__ import annotations

import pathlib
import sys
import types

_ROOT = pathlib.Path(__file__).resolve().parents[1]
_CC = _ROOT / "custom_components"

if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

# Namespace package "custom_components"
if "custom_components" not in sys.modules:
    cc = types.ModuleType("custom_components")
    cc.__path__ = [str(_CC)]
    sys.modules["custom_components"] = cc

# Stub "custom_components.aqlc" so the real __init__ (which imports Home
# Assistant) is bypassed; submodules still import via __path__.
if "custom_components.aqlc" not in sys.modules:
    aqlc = types.ModuleType("custom_components.aqlc")
    aqlc.__path__ = [str(_CC / "aqlc")]
    sys.modules["custom_components.aqlc"] = aqlc
