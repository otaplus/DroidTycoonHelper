from __future__ import annotations

from typing import Callable

import customtkinter as ctk

from src.economy import (
    analyze_crit_build,
    compute_economy_summary,
    evaluate_rebirth_plan,
    recommend_purchases,
)
from src.models import GameData, UserState, format_credits, format_duration
from src.ui.theme import COLORS


class CalculatorTab(ctk.CTkScrollableFrame):
    """Pestaña de economía del tycoon, prioridades de compra, Rebirth y Crítico/Multi-Strike."""

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        get_data: Callable[[], GameData],
        get_state: Callable[[], UserState],
        on_state_changed: Callable[[str], None],
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self._get_data = get_data
        self._get_state = get_state
        self._on_state_changed = on_state_changed

        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        self._build_kpi_row()
        self._build_settings_bar()
        self._build_rebirth_panel()
        self._build_priority_panel()
        self._build_crit_panel()
        self.refresh()

    def _build_kpi_row(self) -> None:
        kpi_frame = ctk.CTkFrame(self, fg_color="transparent")
        kpi_frame.grid(row=0, column=0, columnspan=2, sticky="ew", padx=4, pady=(2, 8))
        kpi_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self.kpi_unlocked = self._make_kpi_card(kpi_frame, 0, "Droids Desbloqueados", "0 / 0", COLORS["accent"])
        self.kpi_income = self._make_kpi_card(kpi_frame, 1, "Ingreso Estimado", "0 /s", COLORS["success"])
        self.kpi_remaining = self._make_kpi_card(kpi_frame, 2, "Costo Restante (Base)", "0 cr", COLORS["gold"])
        self.kpi_eta = self._make_kpi_card(kpi_frame, 3, "Meta Próximo Rebirth", "—", "#C084FC")

    def _make_kpi_card(self, parent: ctk.CTkBaseClass, col: int, title: str, initial: str, accent: str) -> tuple[ctk.CTkLabel, ctk.CTkLabel]:
        card = ctk.CTkFrame(parent, fg_color=COLORS["bg_panel"], border_width=1, border_color=COLORS["border"], corner_radius=10)
        card.grid(row=0, column=col, sticky="ew", padx=4)
        ctk.CTkLabel(card, text=title, font=ctk.CTkFont(size=11, weight="bold"), text_color=COLORS["text_secondary"]).pack(
            anchor="w", padx=12, pady=(10, 2)
        )
        val_lbl = ctk.CTkLabel(card, text=initial, font=ctk.CTkFont(size=18, weight="bold"), text_color=accent)
        val_lbl.pack(anchor="w", padx=12)
        sub_lbl = ctk.CTkLabel(card, text="", font=ctk.CTkFont(size=11), text_color=COLORS["text_muted"])
        sub_lbl.pack(anchor="w", padx=12, pady=(0, 10))
        return val_lbl, sub_lbl

    def _build_settings_bar(self) -> None:
        bar = ctk.CTkFrame(self, fg_color=COLORS["bg_panel"], border_width=1, border_color=COLORS["border"], corner_radius=10)
        bar.grid(row=1, column=0, columnspan=2, sticky="ew", padx=8, pady=(0, 10))
        bar.grid_columnconfigure((1, 3, 5), weight=1)

        state = self._get_state()

        ctk.CTkLabel(bar, text="Multiplicador global (x):", text_color=COLORS["text_secondary"]).grid(row=0, column=0, padx=(12, 6), pady=10, sticky="w")
        self.mult_var = ctk.StringVar(value=f"{state.global_multiplier:g}")
        mult_entry = ctk.CTkEntry(bar, textvariable=self.mult_var, width=85, fg_color=COLORS["bg_input"], border_color=COLORS["border"])
        mult_entry.grid(row=0, column=1, padx=(0, 12), pady=10, sticky="w")
        mult_entry.bind("<Return>", lambda _: self._apply_economy_inputs())
        mult_entry.bind("<FocusOut>", lambda _: self._apply_economy_inputs())

        ctk.CTkLabel(bar, text="Créditos actuales:", text_color=COLORS["text_secondary"]).grid(row=0, column=2, padx=(6, 6), pady=10, sticky="w")
        self.credits_var = ctk.StringVar(value=f"{state.current_credits:g}")
        credits_entry = ctk.CTkEntry(bar, textvariable=self.credits_var, width=130, fg_color=COLORS["bg_input"], border_color=COLORS["border"])
        credits_entry.grid(row=0, column=3, padx=(0, 12), pady=10, sticky="w")
        credits_entry.bind("<Return>", lambda _: self._apply_economy_inputs())
        credits_entry.bind("<FocusOut>", lambda _: self._apply_economy_inputs())

        ctk.CTkLabel(bar, text="Rebirth objetivo:", text_color=COLORS["text_secondary"]).grid(row=0, column=4, padx=(6, 6), pady=10, sticky="w")
        self.rebirth_var = ctk.StringVar(value=f"Rebirth {state.target_rebirth}")
        self.rebirth_menu = ctk.CTkOptionMenu(
            bar,
            variable=self.rebirth_var,
            values=["Rebirth 1"],
            fg_color=COLORS["bg_card"],
            button_color=COLORS["accent"],
            command=lambda _: self._apply_economy_inputs(),
        )
        self.rebirth_menu.grid(row=0, column=5, padx=(0, 10), pady=10, sticky="w")

        self.slot_bonus_var = ctk.BooleanVar(value=state.slot_bonus_enabled)
        ctk.CTkSwitch(
            bar,
            text="Bono ranura (+10%)",
            variable=self.slot_bonus_var,
            progress_color=COLORS["success"],
            command=self._apply_economy_inputs,
        ).grid(row=0, column=6, padx=10, pady=10, sticky="e")

        ctk.CTkButton(
            bar,
            text="Aplicar",
            width=80,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            text_color="#04121F",
            font=ctk.CTkFont(weight="bold"),
            command=self._apply_economy_inputs,
        ).grid(row=0, column=7, padx=(0, 12), pady=10)

    def _build_rebirth_panel(self) -> None:
        self.rebirth_card = ctk.CTkFrame(self, fg_color=COLORS["bg_panel"], border_width=1, border_color=COLORS["border"], corner_radius=10)
        self.rebirth_card.grid(row=2, column=0, sticky="nsew", padx=(8, 5), pady=(0, 10))
        self.rebirth_card.grid_columnconfigure(0, weight=1)

    def _build_priority_panel(self) -> None:
        self.priority_card = ctk.CTkFrame(self, fg_color=COLORS["bg_panel"], border_width=1, border_color=COLORS["border"], corner_radius=10)
        self.priority_card.grid(row=2, column=1, sticky="nsew", padx=(5, 8), pady=(0, 10))
        self.priority_card.grid_columnconfigure(0, weight=1)

    def _build_crit_panel(self) -> None:
        self.crit_card = ctk.CTkFrame(self, fg_color=COLORS["bg_panel"], border_width=1, border_color=COLORS["border"], corner_radius=10)
        self.crit_card.grid(row=3, column=0, columnspan=2, sticky="ew", padx=8, pady=(0, 10))
        self.crit_card.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkLabel(
            self.crit_card,
            text="Calculadora de Crítico y Multi-Strike (inspirada en Droid Archives)",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=COLORS["accent"],
            anchor="w",
        ).grid(row=0, column=0, columnspan=2, sticky="w", padx=14, pady=(12, 8))

        controls = ctk.CTkFrame(self.crit_card, fg_color=COLORS["bg_card"], corner_radius=8)
        controls.grid(row=1, column=0, sticky="nsew", padx=(14, 8), pady=(0, 12))
        controls.grid_columnconfigure(1, weight=1)

        state = self._get_state()

        self.crit_chance_var = ctk.DoubleVar(value=state.crit_chance_pct)
        self.crit_dmg_var = ctk.DoubleVar(value=state.crit_damage_mult)
        self.multistrike_var = ctk.DoubleVar(value=state.multistrike_pct)
        self.base_dmg_var = ctk.StringVar(value=f"{state.pickaxe_base_damage:g}")
        self.chopper_var = ctk.BooleanVar(value=state.chopper_bonus_enabled)

        self.crit_chance_lbl = self._add_slider_row(controls, 0, "Prob. Crítico base (%):", self.crit_chance_var, 0, 100, 100, "{:.0f}%")
        self.crit_dmg_lbl = self._add_slider_row(controls, 1, "Multiplicador Crítico:", self.crit_dmg_var, 1.5, 10.0, 85, "{:.1f}x")
        self.multistrike_lbl = self._add_slider_row(controls, 2, "Prob. Multi-Strike (%):", self.multistrike_var, 0, 100, 100, "{:.0f}%")

        ctk.CTkLabel(controls, text="Daño base de pico:", text_color=COLORS["text_secondary"]).grid(row=3, column=0, sticky="w", padx=12, pady=6)
        dmg_entry = ctk.CTkEntry(controls, textvariable=self.base_dmg_var, width=100, fg_color=COLORS["bg_input"], border_color=COLORS["border"])
        dmg_entry.grid(row=3, column=1, sticky="w", padx=12, pady=6)
        dmg_entry.bind("<Return>", lambda _: self._update_crit_view())
        dmg_entry.bind("<FocusOut>", lambda _: self._update_crit_view())

        ctk.CTkSwitch(
            controls,
            text="Chopper equipado como compañero (+25% Crítico plano)",
            variable=self.chopper_var,
            progress_color=COLORS["gold"],
            command=self._update_crit_view,
        ).grid(row=4, column=0, columnspan=3, sticky="w", padx=12, pady=(4, 12))

        results = ctk.CTkFrame(self.crit_card, fg_color=COLORS["bg_card"], corner_radius=8)
        results.grid(row=1, column=1, sticky="nsew", padx=(8, 14), pady=(0, 12))
        results.grid_columnconfigure(0, weight=1)

        self.crit_result_lbl = ctk.CTkLabel(
            results,
            text="",
            justify="left",
            anchor="nw",
            text_color=COLORS["text_primary"],
            font=ctk.CTkFont(size=13),
            wraplength=430,
        )
        self.crit_result_lbl.grid(row=0, column=0, sticky="nsew", padx=14, pady=12)

    def _add_slider_row(
        self,
        parent: ctk.CTkBaseClass,
        row: int,
        label: str,
        var: ctk.DoubleVar,
        from_: float,
        to: float,
        steps: int,
        fmt: str,
    ) -> ctk.CTkLabel:
        ctk.CTkLabel(parent, text=label, text_color=COLORS["text_secondary"]).grid(row=row, column=0, sticky="w", padx=12, pady=6)
        val_lbl = ctk.CTkLabel(parent, text=fmt.format(var.get()), text_color=COLORS["gold"], font=ctk.CTkFont(weight="bold"), width=54)
        val_lbl.grid(row=row, column=2, sticky="e", padx=(6, 12), pady=6)

        slider = ctk.CTkSlider(
            parent,
            from_=from_,
            to=to,
            number_of_steps=steps,
            variable=var,
            progress_color=COLORS["accent"],
            command=lambda v, l=val_lbl, f=fmt: self._on_crit_slider(float(v), l, f),
        )
        slider.grid(row=row, column=1, sticky="ew", padx=8, pady=6)
        return val_lbl

    def _on_crit_slider(self, value: float, label: ctk.CTkLabel, fmt: str) -> None:
        label.configure(text=fmt.format(value))
        self._update_crit_view()

    def _parse_float(self, text: str, default: float, minimum: float = 0.0) -> float:
        cleaned = text.strip().replace(",", ".").replace(" ", "")
        try:
            return max(minimum, float(cleaned))
        except ValueError:
            return default

    def _apply_economy_inputs(self) -> None:
        state = self._get_state()
        state.global_multiplier = self._parse_float(self.mult_var.get(), state.global_multiplier, 0.1)
        state.current_credits = self._parse_float(self.credits_var.get(), state.current_credits, 0.0)
        state.slot_bonus_enabled = bool(self.slot_bonus_var.get())

        rb_text = self.rebirth_var.get().replace("Rebirth", "").strip()
        try:
            state.target_rebirth = max(1, int(rb_text))
        except ValueError:
            pass

        self.mult_var.set(f"{state.global_multiplier:g}")
        self.credits_var.set(f"{state.current_credits:g}")
        self._on_state_changed("calculator")

    def _update_crit_view(self) -> None:
        state = self._get_state()
        state.crit_chance_pct = float(self.crit_chance_var.get())
        state.crit_damage_mult = float(self.crit_dmg_var.get())
        state.multistrike_pct = float(self.multistrike_var.get())
        state.pickaxe_base_damage = self._parse_float(self.base_dmg_var.get(), state.pickaxe_base_damage, 1.0)
        state.chopper_bonus_enabled = bool(self.chopper_var.get())

        self.crit_chance_lbl.configure(text=f"{state.crit_chance_pct:.0f}%")
        self.crit_dmg_lbl.configure(text=f"{state.crit_damage_mult:.1f}x")
        self.multistrike_lbl.configure(text=f"{state.multistrike_pct:.0f}%")

        analysis = analyze_crit_build(
            crit_chance_pct=state.crit_chance_pct,
            crit_damage_mult=state.crit_damage_mult,
            multistrike_pct=state.multistrike_pct,
            base_damage=state.pickaxe_base_damage,
            chopper_bonus=state.chopper_bonus_enabled,
        )

        text = (
            f"Probabilidad de Crítico efectiva: {analysis.effective_crit_chance_pct:.0f}%\n"
            f"Multiplicador promedio por golpe: {analysis.avg_multiplier_per_hit:.2f}x\n"
            f"Daño efectivo promedio / golpe: {format_credits(analysis.avg_damage_per_hit)}\n\n"
            f"Impacto de tu siguiente mejora:\n"
            f"  • +5% Prob. Crítico  ->  +{analysis.gain_plus_crit_chance_pct:.2f}% DPS\n"
            f"  • +0.5x Daño Crítico ->  +{analysis.gain_plus_crit_damage_pct:.2f}% DPS\n"
            f"  • +5% Multi-Strike   ->  +{analysis.gain_plus_multistrike_pct:.2f}% DPS\n\n"
            f"Recomendación: {analysis.best_upgrade_advice}"
        )
        self.crit_result_lbl.configure(text=text)
        self._on_state_changed("crit")

    def refresh(self) -> None:
        """Recalcula todos los paneles económicos, de Rebirth y prioridades."""
        data = self._get_data()
        state = self._get_state()

        rebirth_options = [f"Rebirth {rb.level}" for rb in data.rebirths] or ["Rebirth 1"]
        self.rebirth_menu.configure(values=rebirth_options)
        target_label = f"Rebirth {state.target_rebirth}"
        if target_label not in rebirth_options:
            target_label = rebirth_options[0]
            state.target_rebirth = data.rebirths[0].level if data.rebirths else 1
        self.rebirth_var.set(target_label)

        summary = compute_economy_summary(data, state)
        pct = (summary.unlocked_count / summary.total_droids * 100.0) if summary.total_droids else 0.0

        self.kpi_unlocked[0].configure(text=f"{summary.unlocked_count} / {summary.total_droids}")
        self.kpi_unlocked[1].configure(text=f"{pct:.1f}% del catálogo ({summary.active_count} activos)")

        self.kpi_income[0].configure(text=f"{format_credits(summary.income_per_sec)} /s")
        self.kpi_income[1].configure(text=f"{format_credits(summary.income_per_hour)} /hora")

        self.kpi_remaining[0].configure(text=f"{format_credits(summary.remaining_base_cost)} cr")
        self.kpi_remaining[1].configure(text=f"Sig. variantes: {format_credits(summary.remaining_next_tier_cost)} cr")

        plan = evaluate_rebirth_plan(data, state, summary.income_per_sec)
        if plan is not None:
            if plan.ready_to_rebirth:
                self.kpi_eta[0].configure(text="¡LISTO!")
                self.kpi_eta[1].configure(text=plan.rebirth.title)
            else:
                self.kpi_eta[0].configure(text=format_duration(plan.eta_seconds))
                self.kpi_eta[1].configure(text=f"Faltan {format_credits(plan.credits_missing)} cr")
        else:
            self.kpi_eta[0].configure(text="—")
            self.kpi_eta[1].configure(text="")

        self._render_rebirth_plan(plan)
        self._render_priorities(data, state)
        self._render_crit_readonly()

    def _render_crit_readonly(self) -> None:
        state = self._get_state()
        analysis = analyze_crit_build(
            crit_chance_pct=state.crit_chance_pct,
            crit_damage_mult=state.crit_damage_mult,
            multistrike_pct=state.multistrike_pct,
            base_damage=state.pickaxe_base_damage,
            chopper_bonus=state.chopper_bonus_enabled,
        )
        self.crit_result_lbl.configure(
            text=(
                f"Probabilidad de Crítico efectiva: {analysis.effective_crit_chance_pct:.0f}%\n"
                f"Multiplicador promedio por golpe: {analysis.avg_multiplier_per_hit:.2f}x\n"
                f"Daño efectivo promedio / golpe: {format_credits(analysis.avg_damage_per_hit)}\n\n"
                f"Impacto de tu siguiente mejora:\n"
                f"  • +5% Prob. Crítico  ->  +{analysis.gain_plus_crit_chance_pct:.2f}% DPS\n"
                f"  • +0.5x Daño Crítico ->  +{analysis.gain_plus_crit_damage_pct:.2f}% DPS\n"
                f"  • +5% Multi-Strike   ->  +{analysis.gain_plus_multistrike_pct:.2f}% DPS\n\n"
                f"Recomendación: {analysis.best_upgrade_advice}"
            )
        )

    def _render_rebirth_plan(self, plan) -> None:
        for child in self.rebirth_card.winfo_children():
            child.destroy()

        ctk.CTkLabel(
            self.rebirth_card,
            text="Planificador de Próximo Rebirth",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=COLORS["gold"],
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=14, pady=(12, 4))

        if plan is None:
            ctk.CTkLabel(self.rebirth_card, text="Sin datos de Rebirth cargados.", text_color=COLORS["text_muted"]).grid(
                row=1, column=0, padx=14, pady=12, sticky="w"
            )
            return

        rb = plan.rebirth
        summary_txt = (
            f"{rb.title}  •  Costo: {format_credits(rb.credit_cost)} cr\n"
            f"Recompensa: {rb.reward}\n"
            f"Faltan: {format_credits(plan.credits_missing)} cr  |  ETA: {format_duration(plan.eta_seconds)}"
        )
        ctk.CTkLabel(
            self.rebirth_card,
            text=summary_txt,
            justify="left",
            anchor="w",
            text_color=COLORS["text_primary"],
            wraplength=440,
        ).grid(row=1, column=0, sticky="w", padx=14, pady=(0, 8))

        for idx, req in enumerate(plan.requirements_status, start=2):
            row_frame = ctk.CTkFrame(self.rebirth_card, fg_color=COLORS["bg_card"], corner_radius=8)
            row_frame.grid(row=idx, column=0, sticky="ew", padx=14, pady=3)
            row_frame.grid_columnconfigure(0, weight=1)

            current_name = req.current_tier.name_es if req.current_tier else "Bloqueado"
            if req.current_tier and not req.is_active_in_base:
                current_name += " (inactivo en base)"
            status_txt = "LISTO" if req.is_satisfied else f"Tienes: {current_name}"
            status_color = COLORS["success"] if req.is_satisfied else COLORS["warning"]

            ctk.CTkLabel(
                row_frame,
                text=f"{req.droid_name}  ({req.required_tier.name_es}+)",
                font=ctk.CTkFont(weight="bold"),
                text_color=COLORS["text_primary"],
                anchor="w",
            ).grid(row=0, column=0, sticky="w", padx=10, pady=6)

            ctk.CTkLabel(
                row_frame,
                text=status_txt,
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color=status_color,
                anchor="e",
            ).grid(row=0, column=1, sticky="e", padx=10, pady=6)

        if rb.tip:
            ctk.CTkLabel(
                self.rebirth_card,
                text=f"Consejo: {rb.tip}",
                text_color=COLORS["text_muted"],
                font=ctk.CTkFont(size=11),
                justify="left",
                anchor="w",
                wraplength=440,
            ).grid(row=len(plan.requirements_status) + 2, column=0, sticky="w", padx=14, pady=(8, 12))

    def _render_priorities(self, data: GameData, state: UserState) -> None:
        for child in self.priority_card.winfo_children():
            child.destroy()

        ctk.CTkLabel(
            self.priority_card,
            text="Prioridades de Compra Recomendadas (ROI)",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=COLORS["success"],
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=14, pady=(12, 4))

        recs = recommend_purchases(data, state, limit=6)
        if not recs:
            ctk.CTkLabel(
                self.priority_card,
                text="¡Has completado todas las mejoras con créditos disponibles!",
                text_color=COLORS["text_muted"],
            ).grid(row=1, column=0, padx=14, pady=16, sticky="w")
            return

        for idx, rec in enumerate(recs, start=1):
            row = ctk.CTkFrame(self.priority_card, fg_color=COLORS["bg_card"], corner_radius=8)
            row.grid(row=idx, column=0, sticky="ew", padx=14, pady=3)
            row.grid_columnconfigure(0, weight=1)

            rb_badge = " [Rebirth]" if rec.needed_for_target_rebirth else ""
            title = f"{rec.droid.name} — {rec.action_label}{rb_badge}"
            subtitle = (
                f"Costo: {format_credits(rec.cost)} cr  •  "
                f"+{format_credits(rec.income_gain_per_sec)} /s  •  "
                f"ROI: {format_duration(rec.payback_seconds)}"
            )

            ctk.CTkLabel(
                row,
                text=title,
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color=COLORS["gold"] if rec.needed_for_target_rebirth else COLORS["text_primary"],
                anchor="w",
            ).grid(row=0, column=0, sticky="w", padx=10, pady=(6, 0))

            ctk.CTkLabel(
                row,
                text=subtitle,
                font=ctk.CTkFont(size=11),
                text_color=COLORS["text_secondary"],
                anchor="w",
            ).grid(row=1, column=0, sticky="w", padx=10, pady=(0, 6))

            ctk.CTkButton(
                row,
                text="Marcar",
                width=72,
                height=28,
                fg_color=COLORS["accent"],
                hover_color=COLORS["accent_hover"],
                text_color="#04121F",
                font=ctk.CTkFont(size=11, weight="bold"),
                command=lambda did=rec.droid.id, tid=rec.target_tier.id: self._quick_unlock(did, tid),
            ).grid(row=0, column=1, rowspan=2, padx=10, pady=6)

        ctk.CTkLabel(self.priority_card, text="", height=6).grid(row=len(recs) + 1, column=0)

    def _quick_unlock(self, droid_id: str, target_tier_id: str) -> None:
        state = self._get_state()
        state.unlocked_tiers[droid_id] = target_tier_id
        state.active_droids.setdefault(droid_id, True)
        self._on_state_changed("calculator")
