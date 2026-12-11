"""Windows silent-subprocess guard injecting CREATE_NO_WINDOW into subprocess.Popen."""

from __future__ import annotations

import functools
import inspect
import subprocess
import sys

CREATE_NO_WINDOW: int = int(getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000))
CREATE_NEW_CONSOLE: int = int(getattr(subprocess, "CREATE_NEW_CONSOLE", 0x00000010))
DETACHED_PROCESS: int = int(getattr(subprocess, "DETACHED_PROCESS", 0x00000008))


def no_window_flags(flags: int | None = 0) -> int:
    """Return creationflags with CREATE_NO_WINDOW set on Windows unless a new console is requested."""
    base = int(flags or 0)
    if sys.platform != "win32":
        return base
    if base & (CREATE_NEW_CONSOLE | DETACHED_PROCESS):
        return base
    return base | CREATE_NO_WINDOW


def install() -> bool:
    """Wrap subprocess.Popen.__init__ on Windows to inject CREATE_NO_WINDOW automatically."""
    if sys.platform != "win32":
        return False

    orig_init = subprocess.Popen.__init__
    if getattr(orig_init, "_win_silent_patched", False):
        return True

    params = [name for name in inspect.signature(orig_init).parameters if name != "self"]
    cf_idx = params.index("creationflags") if "creationflags" in params else None

    @functools.wraps(orig_init)
    def _silent_popen_init(self, *args, **kwargs):
        if cf_idx is not None and len(args) > cf_idx:
            arg_list = list(args)
            arg_list[cf_idx] = no_window_flags(arg_list[cf_idx])
            args = tuple(arg_list)
        else:
            kwargs["creationflags"] = no_window_flags(kwargs.get("creationflags", 0))
        return orig_init(self, *args, **kwargs)

    _silent_popen_init._win_silent_patched = True  # type: ignore[attr-defined]
    subprocess.Popen.__init__ = _silent_popen_init  # type: ignore[method-assign]
    return True


install()
