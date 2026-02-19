import time
from typing import Callable

def wait_until(predicate: Callable[[], bool], timeout_s: int, interval_s: float = 0.5) -> None:
    end = time.time() + timeout_s
    last_err = None
    while time.time() < end:
        try:
            if predicate():
                return
        except Exception as e:
            last_err = e
        time.sleep(interval_s)
    if last_err:
        raise TimeoutError(f"Condition not met within {timeout_s}s. Last error: {last_err}")
    raise TimeoutError(f"Condition not met within {timeout_s}s.")
