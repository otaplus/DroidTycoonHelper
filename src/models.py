from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class MaterialTier:
    """Variante de calidad de un droid (Base, Oro, Diamante, etc.)."""

    id: str
    name_es: str
    rank: int
    cost_multiplier: float
    income_multiplier: float
    color: str


@dataclass(frozen=True)
class Droid:
    """Definición de un droid en el catálogo."""

    id: str
    name: str
    category: str
    rarity: str
    min_rebirth: int
    base_cost: float
    base_income_per_sec: float
    slot_type: str
    unlock_method: str
    role_bonus: str
    is_fusion: bool = False
    income_percent: float = 0.0
    fusion_recipe: list[str] = field(default_factory=list)
    required_in_rebirths: list[int] = field(default_factory=list)
    tips: str = ""


@dataclass(frozen=True)
class RebirthRequirement:
    """Requisito de droid y variante mínima para un Rebirth."""

    droid: str
    tier_id: str


@dataclass(frozen=True)
class RebirthInfo:
    """Información de un nivel de Rebirth."""

    level: int
    title: str
    credit_cost: float
    reward: str
    requirements: list[RebirthRequirement] = field(default_factory=list)
    tip: str = ""


@dataclass(frozen=True)
class ChecklistItem:
    """Elemento individual del checklist de progresión."""

    id: str
    text: str
    note: str = ""


@dataclass(frozen=True)
class ChecklistPhase:
    """Fase de la guía de progresión en español."""

    id: str
    title: str
    description: str
    items: list[ChecklistItem] = field(default_factory=list)


@dataclass(frozen=True)
class GameData:
    """Contenedor completo de datos cargados desde JSON."""

    game_name: str
    material_tiers: list[MaterialTier]
    droids: list[Droid]
    rebirths: list[RebirthInfo]
    checklist_phases: list[ChecklistPhase]
    quick_tips: list[str]

    def tier_by_id(self, tier_id: str) -> MaterialTier | None:
        """Busca una variante por su identificador."""
        for tier in self.material_tiers:
            if tier.id == tier_id:
                return tier
        return None

    def droid_by_id(self, droid_id: str) -> Droid | None:
        """Busca un droid por su identificador."""
        for droid in self.droids:
            if droid.id == droid_id:
                return droid
        return None

    def droid_by_name(self, name: str) -> Droid | None:
        """Busca un droid por su nombre propio en inglés (sin distinción de mayúsculas)."""
        normalized = name.strip().lower()
        for droid in self.droids:
            if droid.name.lower() == normalized:
                return droid
        return None


@dataclass
class UserState:
    """Estado persistente del jugador y preferencias de la interfaz."""

    unlocked_tiers: dict[str, str] = field(default_factory=dict)
    active_droids: dict[str, bool] = field(default_factory=dict)
    checklist_done: dict[str, bool] = field(default_factory=dict)
    global_multiplier: float = 1.0
    slot_bonus_enabled: bool = True
    current_credits: float = 0.0
    target_rebirth: int = 1
    always_on_top: bool = False
    opacity: float = 0.98
    compact_mode: bool = False
    crit_chance_pct: float = 25.0
    crit_damage_mult: float = 2.0
    multistrike_pct: float = 0.0
    pickaxe_base_damage: float = 100.0
    chopper_bonus_enabled: bool = False


def format_credits(value: float) -> str:
    """Formatea cifras grandes de créditos con sufijos legibles (K, M, B, T, Qa)."""
    if value <= 0:
        return "0"
    suffixes = (
        (1e15, "Qa"),
        (1e12, "T"),
        (1e9, "B"),
        (1e6, "M"),
        (1e3, "K"),
    )
    for threshold, suffix in suffixes:
        if value >= threshold:
            scaled = value / threshold
            formatted = f"{scaled:.2f}".rstrip("0").rstrip(".")
            return f"{formatted} {suffix}"
    if value >= 100:
        return f"{value:,.0f}".replace(",", " ")
    return f"{value:.1f}".rstrip("0").rstrip(".")


def format_duration(seconds: float) -> str:
    """Convierte segundos a texto breve en español."""
    if seconds <= 0:
        return "Inmediato"
    if seconds == float("inf") or seconds > 365 * 86400:
        return "> 1 año"

    total = int(round(seconds))
    if total < 60:
        return f"{total} s"
    minutes, sec = divmod(total, 60)
    if minutes < 60:
        return f"{minutes} m {sec:02d} s"
    hours, minutes = divmod(minutes, 60)
    if hours < 24:
        return f"{hours} h {minutes:02d} m"
    days, hours = divmod(hours, 24)
    return f"{days} d {hours} h"
