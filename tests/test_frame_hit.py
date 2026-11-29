import argparse
import threading

from pytest import CaptureFixture

from shiny_hunter.commands.hit import _format_duration, run
from shiny_hunter.frame_hit import FRAME_RATE, HOLD, RESET_COMBO, RESET_HOLD, Sleep, Spin, hit


class _Clock:
  def __init__(self) -> None:
    self.now = 0.0

  def __call__(self) -> float:
    return self.now


class _Keys:
  def __init__(self, clock: _Clock) -> None:
    self.clock = clock
    self.pressed: list[tuple[str, float]] = []
    self.pressed_at: list[float] = []

  def press(self, combo: str, hold: float) -> None:
    self.pressed.append((combo, hold))
    self.pressed_at.append(self.clock())
    self.clock.now += hold


def _drivers(clock: _Clock, stop: threading.Event) -> tuple[Sleep, Spin]:
  def sleep(seconds: float) -> bool:
    clock.now += seconds
    return stop.is_set()

  def spin() -> None:
    clock.now += 0.001

  return sleep, spin


def test_aprieta_cuando_el_reloj_cruza_el_frame() -> None:
  clock = _Clock()
  keys = _Keys(clock)
  stop = threading.Event()
  sleep, spin = _drivers(clock, stop)
  frame, offset = 100, -4

  assert hit(frame, offset, keys, stop, clock=clock, sleep=sleep, spin=spin) is True

  deadline = (frame + offset) / FRAME_RATE
  assert keys.pressed == [(RESET_COMBO, RESET_HOLD), ("x", HOLD)]
  assert keys.pressed_at[0] < keys.pressed_at[1]
  assert deadline <= keys.pressed_at[1] < deadline + 0.002


def test_wild_aprieta_antes_por_el_sweet_scent() -> None:
  clock = _Clock()
  keys = _Keys(clock)
  stop = threading.Event()
  sleep, spin = _drivers(clock, stop)
  frame, offset, scent = 400, -4, 261

  assert hit(frame, offset, keys, stop, scent=scent, clock=clock, sleep=sleep, spin=spin) is True

  deadline = (frame - scent + offset) / FRAME_RATE
  assert keys.pressed == [(RESET_COMBO, RESET_HOLD), ("x", HOLD)]
  assert keys.pressed_at[1] < (frame + offset) / FRAME_RATE
  assert deadline <= keys.pressed_at[1] < deadline + 0.002


def test_stop_marcado_no_aprieta() -> None:
  clock = _Clock()
  keys = _Keys(clock)
  stop = threading.Event()
  stop.set()
  sleep, spin = _drivers(clock, stop)

  assert hit(10, 0, keys, stop, clock=clock, sleep=sleep, spin=spin) is False
  assert keys.pressed == []


def test_duracion_en_horas_minutos_y_segundos() -> None:
  assert _format_duration(5.577) == "5.577 s"
  assert _format_duration(365.577) == "6 min 5.577 s"
  assert _format_duration(3600.5) == "1 h 0.500 s"
  assert _format_duration(3665.004) == "1 h 1 min 5.004 s"


def test_offset_que_cae_antes_del_inicio_no_espera(capsys: CaptureFixture[str]) -> None:
  code = run(argparse.Namespace(frame=3, offset=-10, scent=0, countdown=5))

  assert code == 2
  assert "offset" in capsys.readouterr().err


def test_scent_que_cae_antes_del_inicio_no_espera(capsys: CaptureFixture[str]) -> None:
  code = run(argparse.Namespace(frame=100, offset=0, scent=261, countdown=5))

  assert code == 2
  assert "scent" in capsys.readouterr().err
