"""Helpers for terminating subprocess process groups."""
import os
import signal


async def kill_process_group(proc) -> None:
    """Kill a process group created with start_new_session=True."""
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    except OSError:
        try:
            proc.kill()
        except ProcessLookupError:
            pass

    if proc.returncode is None:
        await proc.wait()
