from __future__ import annotations

import argparse
import sys
import threading

from shiny_hunter.frame_hit import ACCEPT_KEY, delay_seconds, hit, press_frame
from shiny_hunter.input.keyboard import Keyboard

STOP_KEY = "f12"
DEFAULT_SCENT = 261


def register(subparsers: argparse._SubParsersAction) -> None:
  cmd = subparsers.add_parser("hit", help="Aprieta Aceptar en un frame de PokéFinder.")
  modes = cmd.add_subparsers(dest="mode", required=True)
  _add_mode(modes, "static", "Aprieta en el frame de un pokémon estático.", scent=0)
  wild = _add_mode(modes, "wild", "Aprieta Sweet Scent antes del frame del encuentro.")
  wild.add_argument(
    "--scent",
    type=_non_negative_int,
    default=DEFAULT_SCENT,
    help="Frames de Sweet Scent hasta el encuentro. 261 al aire libre, 268 en cueva.",
  )


def _add_mode(
  modes: argparse._SubParsersAction,
  name: str,
  help: str,
  scent: int | None = None,
) -> argparse.ArgumentParser:
  mode = modes.add_parser(name, help=help)
  mode.add_argument("--frame", type=_non_negative_int, required=True, help="Frame de PokéFinder.")
  mode.add_argument(
    "--offset",
    type=int,
    default=0,
    help="Frames de corrección de la máquina. Si cayó tarde, un offset negativo. Default: 0.",
  )
  mode.add_argument("--countdown", type=int, default=5)
  if scent is None:
    mode.set_defaults(func=run)
  else:
    mode.set_defaults(func=run, scent=scent)
  return mode


def run(args: argparse.Namespace) -> int:
  press = press_frame(args.frame, args.offset, args.scent)
  if press < 0:
    print(
      f"Error: el frame {args.frame} con offset {args.offset} "
      f"y sweet scent {args.scent} queda antes del inicio.",
      file=sys.stderr,
    )
    return 2

  keys = Keyboard()
  stop = threading.Event()
  listener = keys.listen([(keys.parse_key(STOP_KEY), stop.set)])
  try:
    if not _countdown(args.countdown, stop):
      return 1
    seconds = delay_seconds(args.frame, args.offset, args.scent)
    print(_status(args.frame, args.offset, args.scent, press, seconds))
    if not hit(args.frame, args.offset, keys, stop, scent=args.scent):
      print("Detenido antes de apretar.")
      return 1
    print(f"Listo: se apretó {ACCEPT_KEY}.")
  except KeyboardInterrupt:
    return 1
  finally:
    listener.stop()
  return 0


def _status(frame: int, offset: int, scent: int, press: int, seconds: float) -> str:
  when = _format_duration(seconds)
  if scent:
    return (
      f"Frame {frame} (sweet scent {scent}, offset {offset:+d}): "
      f"apretando {ACCEPT_KEY} en el frame {press}, en {when}. [{STOP_KEY.upper()}] corta."
    )
  return (
    f"Frame {frame} (offset {offset:+d}): "
    f"apretando {ACCEPT_KEY} en {when}. [{STOP_KEY.upper()}] corta."
  )


def _non_negative_int(value: str) -> int:
  try:
    number = int(value)
  except ValueError:
    raise argparse.ArgumentTypeError(f"se esperaba un entero, llegó {value!r}") from None
  if number < 0:
    raise argparse.ArgumentTypeError("no puede ser negativo")
  return number


def _format_duration(seconds: float) -> str:
  millis = round(seconds * 1000)
  hours, rem = divmod(millis, 3_600_000)
  minutes, rem = divmod(rem, 60_000)
  secs, ms = divmod(rem, 1000)
  parts: list[str] = []
  if hours:
    parts.append(f"{hours} h")
  if minutes:
    parts.append(f"{minutes} min")
  parts.append(f"{secs}.{ms:03d} s")
  return " ".join(parts)


def _countdown(seconds: int, stop: threading.Event) -> bool:
  for remaining in range(seconds, 0, -1):
    print(f"Empezando en {remaining}... (dejá Playback visible y en primer plano)")
    if stop.wait(1):
      return False
  return True
