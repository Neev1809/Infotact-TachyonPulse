"""CPU-light target process used for Tachyon attach experiments."""

import os
import time


def compute_batch() -> int:
    """Perform enough nested Python work to appear in a sample profile."""
    return sum(square(number) for number in range(250))


def square(number: int) -> int:
    return number * number


def main() -> None:
    print(f"TachyonPulse spin target PID: {os.getpid()}", flush=True)
    while True:
        compute_batch()
        time.sleep(0.001)


if __name__ == "__main__":
    main()
