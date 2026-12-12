from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from src.models import UserState
from src.paths import get_user_state_path


class StateManager:
    """Gestiona la carga y guardado automático del progreso del usuario en AppData."""

    def __init__(self, state_path: Path | None = None) -> None:
        self.state_path = state_path if state_path is not None else get_user_state_path()

    def load(self) -> UserState:
        """Carga el estado guardado o devuelve valores predeterminados si no existe."""
        if not self.state_path.exists():
            return UserState()
        try:
            raw = json.loads(self.state_path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                return UserState()
        except (OSError, json.JSONDecodeError):
            return UserState()

        defaults = UserState()
        return UserState(
            unlocked_tiers={str(k): str(v) for k, v in raw.get("unlocked_tiers", {}).items()},
            active_droids={str(k): bool(v) for k, v in raw.get("active_droids", {}).items()},
            checklist_done={str(k): bool(v) for k, v in raw.get("checklist_done", {}).items()},
            global_multiplier=max(0.1, float(raw.get("global_multiplier", defaults.global_multiplier))),
            slot_bonus_enabled=bool(raw.get("slot_bonus_enabled", defaults.slot_bonus_enabled)),
            current_credits=max(0.0, float(raw.get("current_credits", defaults.current_credits))),
            target_rebirth=max(1, int(raw.get("target_rebirth", defaults.target_rebirth))),
            always_on_top=bool(raw.get("always_on_top", defaults.always_on_top)),
            opacity=min(1.0, max(0.55, float(raw.get("opacity", defaults.opacity)))),
            compact_mode=bool(raw.get("compact_mode", defaults.compact_mode)),
            crit_chance_pct=min(100.0, max(0.0, float(raw.get("crit_chance_pct", defaults.crit_chance_pct)))),
            crit_damage_mult=max(1.0, float(raw.get("crit_damage_mult", defaults.crit_damage_mult))),
            multistrike_pct=min(100.0, max(0.0, float(raw.get("multistrike_pct", defaults.multistrike_pct)))),
            pickaxe_base_damage=max(1.0, float(raw.get("pickaxe_base_damage", defaults.pickaxe_base_damage))),
            chopper_bonus_enabled=bool(raw.get("chopper_bonus_enabled", defaults.chopper_bonus_enabled)),
        )

    def save(self, state: UserState) -> None:
        """Guarda el estado de forma segura usando escritura atómica temporal."""
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = self.state_path.with_suffix(".tmp")
        payload = json.dumps(asdict(state), indent=2, ensure_ascii=False)
        temp_path.write_text(payload, encoding="utf-8")
        temp_path.replace(self.state_path)
