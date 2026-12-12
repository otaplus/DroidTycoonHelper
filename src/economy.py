from __future__ import annotations

from dataclasses import dataclass

from src.models import Droid, GameData, MaterialTier, RebirthInfo, UserState


@dataclass(frozen=True)
class EconomySummary:
    """Resumen económico global basado en los droids desbloqueados del usuario."""

    unlocked_count: int
    total_droids: int
    active_count: int
    income_per_sec: float
    income_per_min: float
    income_per_hour: float
    remaining_base_cost: float
    remaining_next_tier_cost: float


@dataclass(frozen=True)
class PurchaseRecommendation:
    """Recomendación priorizada de compra o mejora."""

    droid: Droid
    action_label: str
    target_tier: MaterialTier
    cost: float
    income_gain_per_sec: float
    payback_seconds: float
    needed_for_target_rebirth: bool
    score: float


@dataclass(frozen=True)
class RebirthRequirementStatus:
    """Estado individual de un requisito de droid para un Rebirth."""

    droid_name: str
    required_tier: MaterialTier
    current_tier: MaterialTier | None
    is_satisfied: bool
    is_active_in_base: bool


@dataclass(frozen=True)
class RebirthPlan:
    """Evaluación completa de preparación para el Rebirth objetivo."""

    rebirth: RebirthInfo
    credits_missing: float
    eta_seconds: float
    requirements_status: list[RebirthRequirementStatus]
    all_droids_ready: bool
    ready_to_rebirth: bool


@dataclass(frozen=True)
class CritAnalysis:
    """Resultado de la calculadora de Crítico y Multi-Strike."""

    effective_crit_chance_pct: float
    avg_multiplier_per_hit: float
    avg_damage_per_hit: float
    gain_plus_crit_chance_pct: float
    gain_plus_crit_damage_pct: float
    gain_plus_multistrike_pct: float
    best_upgrade_advice: str


def get_droid_tier_cost(droid: Droid, tier: MaterialTier) -> float:
    """Calcula el costo estimado de un droid en una variante dada."""
    return round(droid.base_cost * tier.cost_multiplier, 2)


def get_droid_income(
    droid: Droid,
    tier: MaterialTier,
    global_multiplier: float = 1.0,
    apply_slot_bonus: bool = False,
) -> float:
    """Calcula los créditos por segundo estimados de un droid según su variante y bonos."""
    slot_factor = 1.10 if apply_slot_bonus else 1.0
    return droid.base_income_per_sec * tier.income_multiplier * global_multiplier * slot_factor


def get_next_tier(data: GameData, current_tier_id: str | None) -> MaterialTier | None:
    """Devuelve la siguiente variante superior, o 'base' si aún está bloqueado."""
    if not current_tier_id or current_tier_id == "locked":
        return data.material_tiers[0] if data.material_tiers else None
    current = data.tier_by_id(current_tier_id)
    if current is None:
        return data.material_tiers[0] if data.material_tiers else None
    for tier in data.material_tiers:
        if tier.rank == current.rank + 1:
            return tier
    return None


def compute_economy_summary(data: GameData, state: UserState) -> EconomySummary:
    """Calcula ingresos totales, porcentaje de colección y costos restantes."""
    unlocked_count = 0
    active_count = 0
    total_income_sec = 0.0
    total_iconic_pct = 0.0
    remaining_base_cost = 0.0
    remaining_next_tier_cost = 0.0

    base_tier = data.material_tiers[0]

    for droid in data.droids:
        tier_id = state.unlocked_tiers.get(droid.id, "locked")
        tier = data.tier_by_id(tier_id) if tier_id != "locked" else None

        if tier is None:
            remaining_base_cost += get_droid_tier_cost(droid, base_tier)
            remaining_next_tier_cost += get_droid_tier_cost(droid, base_tier)
            continue

        unlocked_count += 1
        is_active = state.active_droids.get(droid.id, True)
        if is_active:
            active_count += 1
            if droid.income_percent > 0:
                total_iconic_pct += droid.income_percent * tier.income_multiplier
            else:
                total_income_sec += get_droid_income(
                    droid,
                    tier,
                    global_multiplier=state.global_multiplier,
                    apply_slot_bonus=state.slot_bonus_enabled,
                )

        next_tier = get_next_tier(data, tier.id)
        if next_tier is not None:
            delta_cost = max(0.0, get_droid_tier_cost(droid, next_tier) - get_droid_tier_cost(droid, tier))
            remaining_next_tier_cost += delta_cost

    if total_iconic_pct > 0:
        total_income_sec *= 1.0 + (total_iconic_pct / 100.0)

    return EconomySummary(
        unlocked_count=unlocked_count,
        total_droids=len(data.droids),
        active_count=active_count,
        income_per_sec=total_income_sec,
        income_per_min=total_income_sec * 60.0,
        income_per_hour=total_income_sec * 3600.0,
        remaining_base_cost=remaining_base_cost,
        remaining_next_tier_cost=remaining_next_tier_cost,
    )


def evaluate_rebirth_plan(
    data: GameData,
    state: UserState,
    income_per_sec: float,
    rebirth_level: int | None = None,
) -> RebirthPlan | None:
    """Evalúa requisitos de créditos y droids para un nivel de Rebirth."""
    target_lvl = rebirth_level if rebirth_level is not None else state.target_rebirth
    rebirth = next((rb for rb in data.rebirths if rb.level == target_lvl), None)
    if rebirth is None:
        return None

    statuses: list[RebirthRequirementStatus] = []
    all_droids_ready = True

    for req in rebirth.requirements:
        req_tier = data.tier_by_id(req.tier_id) or data.material_tiers[0]
        droid = data.droid_by_name(req.droid)
        current_tier: MaterialTier | None = None
        is_active = False

        if droid is not None:
            tier_id = state.unlocked_tiers.get(droid.id, "locked")
            if tier_id != "locked":
                current_tier = data.tier_by_id(tier_id)
            is_active = state.active_droids.get(droid.id, True)

        satisfied = current_tier is not None and current_tier.rank >= req_tier.rank and is_active
        if not satisfied:
            all_droids_ready = False

        statuses.append(
            RebirthRequirementStatus(
                droid_name=req.droid,
                required_tier=req_tier,
                current_tier=current_tier,
                is_satisfied=satisfied,
                is_active_in_base=is_active,
            )
        )

    credits_missing = max(0.0, rebirth.credit_cost - state.current_credits)
    if credits_missing <= 0:
        eta = 0.0
    elif income_per_sec > 0:
        eta = credits_missing / income_per_sec
    else:
        eta = float("inf")

    return RebirthPlan(
        rebirth=rebirth,
        credits_missing=credits_missing,
        eta_seconds=eta,
        requirements_status=statuses,
        all_droids_ready=all_droids_ready,
        ready_to_rebirth=(all_droids_ready and credits_missing <= 0),
    )


def recommend_purchases(
    data: GameData,
    state: UserState,
    limit: int = 8,
) -> list[PurchaseRecommendation]:
    """Ordena compras y mejoras por ROI (tiempo de amortización) y prioridad de Rebirth."""
    target_rebirth = next((rb for rb in data.rebirths if rb.level == state.target_rebirth), None)
    rebirth_needed_map: dict[str, int] = {}
    if target_rebirth is not None:
        for req in target_rebirth.requirements:
            req_tier = data.tier_by_id(req.tier_id)
            if req_tier is not None:
                rebirth_needed_map[req.droid.lower()] = req_tier.rank

    recommendations: list[PurchaseRecommendation] = []
    for droid in data.droids:
        current_id = state.unlocked_tiers.get(droid.id, "locked")
        current_tier = data.tier_by_id(current_id) if current_id != "locked" else None
        next_tier = get_next_tier(data, current_id)
        if next_tier is None:
            continue

        # Los droids Icónicos con costo 0 (Cristales Nova) no entran en ROI por créditos.
        next_cost = get_droid_tier_cost(droid, next_tier)
        if next_cost <= 0:
            continue

        current_income = (
            get_droid_income(droid, current_tier, state.global_multiplier, state.slot_bonus_enabled)
            if current_tier is not None
            else 0.0
        )
        next_income = get_droid_income(droid, next_tier, state.global_multiplier, state.slot_bonus_enabled)
        gain = max(0.0, next_income - current_income)
        if gain <= 0:
            continue

        current_cost = get_droid_tier_cost(droid, current_tier) if current_tier is not None else 0.0
        marginal_cost = max(1.0, next_cost - current_cost)
        payback = marginal_cost / gain

        needed_rank = rebirth_needed_map.get(droid.name.lower(), 0)
        is_needed_for_rebirth = needed_rank > 0 and (current_tier is None or current_tier.rank < needed_rank)

        action_label = f"Desbloquear {next_tier.name_es}" if current_tier is None else f"Subir a {next_tier.name_es}"
        # Menor payback es mejor; si falta para el Rebirth actual recibe un fuerte impulso de prioridad.
        priority_factor = 0.25 if is_needed_for_rebirth else 1.0
        score = payback * priority_factor

        recommendations.append(
            PurchaseRecommendation(
                droid=droid,
                action_label=action_label,
                target_tier=next_tier,
                cost=marginal_cost,
                income_gain_per_sec=gain,
                payback_seconds=payback,
                needed_for_target_rebirth=is_needed_for_rebirth,
                score=score,
            )
        )

    recommendations.sort(key=lambda r: r.score)
    return recommendations[:limit]


def _effective_damage_multiplier(crit_chance_pct: float, crit_damage_mult: float, multistrike_pct: float) -> float:
    """Calcula el multiplicador promedio esperado por golpe combinando Crítico y Multi-Strike."""
    p_crit = min(1.0, max(0.0, crit_chance_pct / 100.0))
    p_multi = min(1.0, max(0.0, multistrike_pct / 100.0))
    c_mult = max(1.0, crit_damage_mult)
    # Golpe normal: 1.0; golpe crítico: c_mult; si activa Multi-Strike sobre crítico, vuelve a escalar.
    expected_crit_factor = (1.0 - p_crit) + p_crit * c_mult * (1.0 + p_multi * (c_mult - 1.0) * 0.5 + p_multi * 0.5)
    return expected_crit_factor


def analyze_crit_build(
    crit_chance_pct: float,
    crit_damage_mult: float,
    multistrike_pct: float,
    base_damage: float,
    chopper_bonus: bool = False,
) -> CritAnalysis:
    """Analiza el daño promedio por golpe y compara qué mejora ofrece mayor ganancia marginal."""
    effective_crit = min(100.0, max(0.0, crit_chance_pct + (25.0 if chopper_bonus else 0.0)))
    current_mult = _effective_damage_multiplier(effective_crit, crit_damage_mult, multistrike_pct)
    avg_damage = base_damage * current_mult

    # Comparar incrementos típicos de tienda: +5% Crit Chance, +0.5x Crit Damage, +5% Multi-Strike
    m_crit = _effective_damage_multiplier(min(100.0, effective_crit + 5.0), crit_damage_mult, multistrike_pct)
    m_dmg = _effective_damage_multiplier(effective_crit, crit_damage_mult + 0.5, multistrike_pct)
    m_multi = _effective_damage_multiplier(effective_crit, crit_damage_mult, min(100.0, multistrike_pct + 5.0))

    gain_crit = ((m_crit / current_mult) - 1.0) * 100.0 if current_mult > 0 else 0.0
    gain_dmg = ((m_dmg / current_mult) - 1.0) * 100.0 if current_mult > 0 else 0.0
    gain_multi = ((m_multi / current_mult) - 1.0) * 100.0 if current_mult > 0 else 0.0

    candidates = [
        (gain_crit, "Prioriza subir Probabilidad de Crítico (+5% da mayor salto actual)."),
        (gain_dmg, "Prioriza subir Multiplicador de Crítico (+0.5x rinde más que probabilidad)."),
        (gain_multi, "Prioriza invertir en Multi-Strike (+5% ofrece la mejor mejora marginal)."),
    ]
    best_gain, best_advice = max(candidates, key=lambda pair: pair[0])
    if best_gain <= 0.05:
        best_advice = "Tu build de crítico está al máximo útil; enfócate en daño base de pico y Cristales Nova."

    return CritAnalysis(
        effective_crit_chance_pct=effective_crit,
        avg_multiplier_per_hit=current_mult,
        avg_damage_per_hit=avg_damage,
        gain_plus_crit_chance_pct=gain_crit,
        gain_plus_crit_damage_pct=gain_dmg,
        gain_plus_multistrike_pct=gain_multi,
        best_upgrade_advice=best_advice,
    )
