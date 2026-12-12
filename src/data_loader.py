from __future__ import annotations

import json
from pathlib import Path

from src.models import (
    ChecklistItem,
    ChecklistPhase,
    Droid,
    GameData,
    MaterialTier,
    RebirthInfo,
    RebirthRequirement,
)
from src.paths import ensure_editable_data_files


class DataLoadError(RuntimeError):
    """Error descriptivo al leer o validar los archivos JSON del juego."""


def _read_json(path: Path) -> dict:
    """Lee un archivo JSON UTF-8 validando sintaxis y estructura raíz."""
    if not path.exists():
        raise DataLoadError(f"No se encontró el archivo de datos: {path}")
    try:
        raw = path.read_text(encoding="utf-8")
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise DataLoadError(
            f"Error de sintaxis JSON en '{path.name}' (línea {exc.lineno}, col {exc.colno}): {exc.msg}"
        ) from exc
    if not isinstance(parsed, dict):
        raise DataLoadError(f"El archivo '{path.name}' debe contener un objeto JSON en la raíz.")
    return parsed


def load_game_data(data_dir: Path | None = None) -> tuple[GameData, Path]:
    """Carga droids.json y progression.json desde la carpeta editable y devuelve (GameData, data_dir)."""
    resolved_dir = data_dir if data_dir is not None else ensure_editable_data_files()
    droids_json = _read_json(resolved_dir / "droids.json")
    progression_json = _read_json(resolved_dir / "progression.json")

    tiers = [
        MaterialTier(
            id=str(item["id"]),
            name_es=str(item["name_es"]),
            rank=int(item["rank"]),
            cost_multiplier=float(item["cost_multiplier"]),
            income_multiplier=float(item["income_multiplier"]),
            color=str(item.get("color", "#94A3B8")),
        )
        for item in droids_json.get("material_tiers", [])
    ]
    tiers.sort(key=lambda t: t.rank)

    if not tiers:
        raise DataLoadError("droids.json debe incluir al menos una variante en 'material_tiers'.")

    droids = [
        Droid(
            id=str(item["id"]),
            name=str(item["name"]),
            category=str(item["category"]),
            rarity=str(item["rarity"]),
            min_rebirth=int(item.get("min_rebirth", 0)),
            base_cost=float(item.get("base_cost", 0)),
            base_income_per_sec=float(item.get("base_income_per_sec", 0)),
            slot_type=str(item.get("slot_type", "Ranura general")),
            unlock_method=str(item.get("unlock_method", "Tienda / Depósito")),
            role_bonus=str(item.get("role_bonus", "")),
            is_fusion=bool(item.get("is_fusion", bool(item.get("fusion_recipe")))),
            income_percent=float(item.get("income_percent", 0.0)),
            fusion_recipe=[str(x) for x in item.get("fusion_recipe", [])],
            required_in_rebirths=[int(x) for x in item.get("required_in_rebirths", [])],
            tips=str(item.get("tips", "")),
        )
        for item in droids_json.get("droids", [])
    ]

    rebirths = [
        RebirthInfo(
            level=int(rb["level"]),
            title=str(rb["title"]),
            credit_cost=float(rb["credit_cost"]),
            reward=str(rb.get("reward", "")),
            requirements=[
                RebirthRequirement(droid=str(req["droid"]), tier_id=str(req["tier_id"]))
                for req in rb.get("requirements", [])
            ],
            tip=str(rb.get("tip", "")),
        )
        for rb in progression_json.get("rebirths", [])
    ]
    rebirths.sort(key=lambda r: r.level)

    phases = [
        ChecklistPhase(
            id=str(phase["id"]),
            title=str(phase["title"]),
            description=str(phase.get("description", "")),
            items=[
                ChecklistItem(
                    id=str(it["id"]),
                    text=str(it["text"]),
                    note=str(it.get("note", "")),
                )
                for it in phase.get("items", [])
            ],
        )
        for phase in progression_json.get("checklist_phases", [])
    ]

    quick_tips = [str(t) for t in progression_json.get("quick_tips", [])]
    game_name = str(droids_json.get("game_name", "Star Wars: Droid Tycoon (Fortnite)"))

    return (
        GameData(
            game_name=game_name,
            material_tiers=tiers,
            droids=droids,
            rebirths=rebirths,
            checklist_phases=phases,
            quick_tips=quick_tips,
        ),
        resolved_dir,
    )
