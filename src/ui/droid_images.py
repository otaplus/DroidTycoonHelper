from __future__ import annotations

from pathlib import Path

import customtkinter as ctk
from PIL import Image

from src.images import get_droid_image_path

# Caché por (id de droid, tamaño en px) para no recodificar PNG en cada filtrado del catálogo.
_cache: dict[tuple[str, int], ctk.CTkImage | None] = {}


def _load_pil_image(image_path: Path) -> Image.Image | None:
    """Abre un PNG y lo convierte a RGBA; devuelve None si el archivo no es una imagen válida."""
    try:
        with Image.open(image_path) as image:
            return image.convert("RGBA").copy()
    except Exception:
        return None


def get_droid_image(droid_id: str, size: int) -> ctk.CTkImage | None:
    """Retrato listo para un CTkLabel, escalado a 'size' px; None si no hay imagen usable."""
    key = (droid_id, size)
    if key in _cache:
        return _cache[key]

    result: ctk.CTkImage | None = None
    image_path = get_droid_image_path(droid_id)
    if image_path is not None:
        pil_image = _load_pil_image(image_path)
        if pil_image is not None:
            try:
                result = ctk.CTkImage(light_image=pil_image, dark_image=pil_image, size=(size, size))
            except Exception:
                result = None

    _cache[key] = result
    return result


def clear_cache() -> None:
    """Vacía la caché (útil tras recargar los JSON o descargar imágenes nuevas)."""
    _cache.clear()
