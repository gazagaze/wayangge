"""Hasil verify -> reward [0,1]. exit cuma gerbang, bukti yang dinilai."""
from __future__ import annotations

R_TIMEOUT = 0.05
R_TIMEOUT_YIELD = 0.30
R_ERROR = 0.0
R_CLEAN = 0.20
R_UNVERIFIED = 0.60
R_STATE = 0.90
R_VERIFIED = 1.00
DUP = 0.5


def reward(exit_code: int, yield_: int, verified: bool | None = None,
           duplicate: bool = False, state_changed: bool = False,
           rank: int = 0) -> float:
    if verified:
        r = R_VERIFIED
    elif exit_code == 124:
        r = R_TIMEOUT_YIELD if yield_ else R_TIMEOUT
    elif exit_code != 0:
        r = R_ERROR
    elif not yield_:
        r = R_CLEAN
    elif state_changed:
        r = R_STATE
    else:
        r = R_UNVERIFIED
    if rank > 0:
        r = r / (1.0 + rank)
    return r * DUP if duplicate else r
