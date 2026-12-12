from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

APP_FOLDER_NAME = "DroidTycoonHelper"


def is_frozen() -> bool:
    """Indica si la aplicación se ejecuta empaquetada con PyInstaller."""
    return bool(getattr(sys, "frozen", False))


def get_bundle_root() -> Path:
    """Devuelve la raíz donde residen los recursos empaquetados (o la raíz del proyecto en dev)."""
    if is_frozen() and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent.parent


def get_app_executable_dir() -> Path:
    """Devuelve la carpeta donde se encuentra el .exe (o la raíz del proyecto en desarrollo)."""
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def get_user_data_dir() -> Path:
    """Carpeta de progreso y preferencias del usuario en %AppData%\\DroidTycoonHelper."""
    appdata = os.environ.get("APPDATA")
    base = Path(appdata) if appdata else Path.home()
    target = base / APP_FOLDER_NAME
    target.mkdir(parents=True, exist_ok=True)
    return target


def get_user_state_path() -> Path:
    """Ruta completa al archivo de progreso y preferencias del usuario."""
    return get_user_data_dir() / "user_state.json"


def _is_dir_writable(directory: Path) -> bool:
    """Comprueba si es posible escribir archivos en una carpeta sin permisos de administrador."""
    try:
        directory.mkdir(parents=True, exist_ok=True)
        probe = directory / ".write_probe.tmp"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
        return True
    except OSError:
        return False


def resolve_editable_data_dir() -> Path:
    """Resuelve la carpeta 'data' editable junto al .exe (con respaldo en %AppData% si no hay escritura)."""
    exe_data_dir = get_app_executable_dir() / "data"
    if exe_data_dir.exists() and _is_dir_writable(exe_data_dir):
        return exe_data_dir

    if _is_dir_writable(get_app_executable_dir()):
        exe_data_dir.mkdir(parents=True, exist_ok=True)
        return exe_data_dir

    fallback = get_user_data_dir() / "data"
    fallback.mkdir(parents=True, exist_ok=True)
    return fallback


def _read_schema_version(path: Path) -> int:
    try:
        return int(json.loads(path.read_text(encoding="utf-8")).get("schema_version", 1))
    except Exception:
        return 0


def ensure_editable_data_files() -> Path:
    """Copia droids.json y progression.json a la carpeta editable o actualiza esquemas antiguos."""
    bundle_data_dir = get_bundle_root() / "data"
    editable_dir = resolve_editable_data_dir()

    for filename in ("droids.json", "progression.json"):
        target_file = editable_dir / filename
        source_file = bundle_data_dir / filename
        if not source_file.exists():
            continue
        if not target_file.exists():
            shutil.copy2(source_file, target_file)
        elif source_file.resolve() != target_file.resolve():
            src_ver = _read_schema_version(source_file)
            dst_ver = _read_schema_version(target_file)
            if src_ver > dst_ver:
                backup = target_file.with_name(f"{target_file.stem}.v{dst_ver}.bak.json")
                shutil.copy2(target_file, backup)
                shutil.copy2(source_file, target_file)

    return editable_dir
