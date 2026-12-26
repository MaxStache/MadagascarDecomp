"""Extra matching passes hooked into reccmp without modifying it."""

from reccmp.compare import core

from .atexit_thunks import match_atexit_thunks
from .statics import match_static_variables


def install() -> None:
    original = core.match_crt_startup

    def match_crt_startup(db, orig_bin, recomp_bin):
        original(db, orig_bin, recomp_bin)
        # Before duplicate names ($E2(101)) are numbered. Statics first: the thunk pass needs them.
        match_static_variables(db)
        match_atexit_thunks(db, orig_bin, recomp_bin)

    core.match_crt_startup = match_crt_startup
