from __future__ import annotations

from pathlib import Path

from src.paths import get_app_executable_dir, get_bundle_root, get_user_data_dir

IMAGES_FOLDER_NAME = "images"
IMAGE_EXTENSION = ".png"


def _priority_dirs() -> list[Path]:
    """Ubicaciones candidatas sin efectos secundarios (no crean carpetas)."""
    candidates = [get_bundle_root() / "data" / IMAGES_FOLDER_NAME]
    exe_dir = get_app_executable_dir() / "data" / IMAGES_FOLDER_NAME
    if exe_dir not in candidates:
        candidates.append(exe_dir)
    return candidates


def get_images_dir() -> Path | None:
    """Devuelve la carpeta de retratos o None si no existe en ninguna ubicación conocida."""
    for directory in _priority_dirs():
        if directory.is_dir():
            return directory

    # Respaldo: carpeta de datos del usuario. get_user_data_dir() crea la carpeta,
    # así que se consulta solo al final y tolerando entornos sin permisos.
    try:
        fallback = get_user_data_dir() / "data" / IMAGES_FOLDER_NAME
    except OSError:
        return None
    return fallback if fallback.is_dir() else None


def get_droid_image_path(droid_id: str) -> Path | None:
    """Ruta del retrato PNG de un droid, o None si no está disponible."""
    directory = get_images_dir()
    if directory is None:
        return None
    image_path = directory / f"{droid_id}{IMAGE_EXTENSION}"
    return image_path if image_path.is_file() else None


def has_droid_image(droid_id: str) -> bool:
    """Indica si existe una imagen para el droid indicado."""
    return get_droid_image_path(droid_id) is not None


def count_droid_images() -> int:
    """Cantidad de retratos disponibles en la carpeta resuelta."""
    directory = get_images_dir()
    if directory is None:
        return 0
    return sum(1 for _ in directory.glob(f"*{IMAGE_EXTENSION}"))
