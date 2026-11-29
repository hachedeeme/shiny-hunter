from __future__ import annotations

import threading
import time
from collections.abc import Callable
from typing import Protocol

FRAME_RATE = 59.7275
ACCEPT_KEY = "x"
HOLD = 1 / FRAME_RATE
RESET_COMBO = "z+x+enter+backspace"
RESET_HOLD = 0.3

# sleep de Windows se va por ~15 ms. Se duerme hasta esta ventana y el resto se afina en un bucle.
_COARSE_MARGIN = 0.02
_FINE_LEAD = 0.015


class _Keys(Protocol):
  def press(self, combo: str, hold: float) -> None: ...


Clock = Callable[[], float]
Sleep = Callable[[float], bool]
Spin = Callable[[], None]


def press_frame(frame: int, offset: int, scent: int = 0) -> int:
  return frame - scent + offset


def delay_seconds(frame: int, offset: int, scent: int = 0) -> float:
  return press_frame(frame, offset, scent) / FRAME_RATE


def hit(
  frame: int,
  offset: int,
  keys: _Keys,
  stop: threading.Event,
  *,
  scent: int = 0,
  clock: Clock = time.perf_counter,
  sleep: Sleep | None = None,
  spin: Spin | None = None,
) -> bool:
  """Resetea y cuenta desde que aprieta las teclas. False si stop corta antes."""
  if stop.is_set():
    return False
  deadline = clock() + delay_seconds(frame, offset, scent)
  keys.press(RESET_COMBO, RESET_HOLD)
  if not _wait_until(deadline, stop, clock, sleep, spin):
    return False
  keys.press(ACCEPT_KEY, HOLD)
  return True


def _noop() -> None:
  return None


def _wait_until(
  deadline: float,
  stop: threading.Event,
  clock: Clock,
  sleep: Sleep | None,
  spin: Spin | None,
) -> bool:
  if sleep is None:
    sleep = stop.wait
  if spin is None:
    spin = _noop
  while True:
    if stop.is_set():
      return False
    remaining = deadline - clock()
    if remaining <= 0:
      return True
    if remaining > _COARSE_MARGIN:
      if sleep(remaining - _FINE_LEAD):
        return False
    else:
      spin()
