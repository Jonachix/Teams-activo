"""Mantiene Teams en "Disponible" simulando actividad cuando el equipo está inactivo.

Uso:  python teams_activo.py            (Ctrl+C para detener)
      python teams_activo.py --hasta 18:30
Solo Windows. No requiere instalar nada.
"""
import argparse
import ctypes
import time
from ctypes import wintypes
from datetime import datetime

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

INPUT_MOUSE = 0
MOUSEEVENTF_MOVE = 0x0001
ES_CONTINUOUS = 0x80000000
ES_SYSTEM_REQUIRED = 0x00000001
ES_DISPLAY_REQUIRED = 0x00000002


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("mi", MOUSEINPUT)]


user32.SendInput.argtypes = (wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int)
user32.SendInput.restype = wintypes.UINT
kernel32.GetTickCount.restype = wintypes.DWORD
kernel32.SetThreadExecutionState.argtypes = (wintypes.DWORD,)
kernel32.SetThreadExecutionState.restype = wintypes.DWORD


def segundos_inactivo():
    info = LASTINPUTINFO(cbSize=ctypes.sizeof(LASTINPUTINFO))
    user32.GetLastInputInfo(ctypes.byref(info))
    # Resta en 32 bits para tolerar el desbordamiento de GetTickCount
    return ((kernel32.GetTickCount() - info.dwTime) & 0xFFFFFFFF) / 1000


def mover_mouse(dx, dy):
    entrada = INPUT(type=INPUT_MOUSE, mi=MOUSEINPUT(dx=dx, dy=dy, dwFlags=MOUSEEVENTF_MOVE))
    if user32.SendInput(1, ctypes.byref(entrada), ctypes.sizeof(INPUT)) != 1:
        raise ctypes.WinError(ctypes.get_last_error())


def simular_actividad():
    # 1 píxel de ida y vuelta: el cursor queda donde estaba
    mover_mouse(1, 0)
    mover_mouse(-1, 0)


def main():
    parser = argparse.ArgumentParser(description="Evita el estado Ausente en Teams.")
    parser.add_argument("--umbral", type=int, default=120,
                        help="segundos de inactividad antes de simular actividad (default: 120)")
    parser.add_argument("--hasta", metavar="HH:MM",
                        help="hora a la que el script se detiene solo")
    args = parser.parse_args()

    fin = None
    if args.hasta:
        fin = datetime.combine(datetime.now().date(),
                               datetime.strptime(args.hasta, "%H:%M").time())

    # Evita que el equipo se suspenda o apague la pantalla mientras corre
    kernel32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED)
    print(f"Activo. Umbral: {args.umbral}s"
          + (f", hasta las {args.hasta}" if fin else "") + ". Ctrl+C para detener.")
    try:
        while fin is None or datetime.now() < fin:
            if segundos_inactivo() >= args.umbral:
                simular_actividad()
                print(f"{datetime.now():%H:%M:%S} actividad simulada")
            time.sleep(15)
    except KeyboardInterrupt:
        pass
    finally:
        kernel32.SetThreadExecutionState(ES_CONTINUOUS)
        print("Detenido.")


if __name__ == "__main__":
    main()
