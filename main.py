from __future__ import annotations

import ctypes
from tkinter import messagebox

from src.data_loader import DataLoadError
from src.ui.app import DroidTycoonApp


def _enable_windows_dpi_awareness() -> None:
    """Activa escalado nítido en pantallas HiDPI de Windows."""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass


def main() -> None:
    """Punto de entrada principal de DroidTycoonHelper."""
    _enable_windows_dpi_awareness()
    try:
        app = DroidTycoonApp()
        app.mainloop()
    except DataLoadError as exc:
        messagebox.showerror("Error al cargar datos", str(exc))


if __name__ == "__main__":
    main()
