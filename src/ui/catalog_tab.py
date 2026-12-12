from __future__ import annotations

from typing import Callable

import customtkinter as ctk

from src.economy import get_droid_income, get_droid_tier_cost
from src.models import Droid, GameData, UserState, format_credits
from src.ui.droid_images import get_droid_image
from src.ui.theme import CATEGORY_COLORS, COLORS, RARITY_COLORS

# Tamaños de los retratos en el catálogo de escritorio
ROW_IMAGE_SIZE = 44
DETAIL_IMAGE_SIZE = 132


class CatalogTab(ctk.CTkFrame):
    """Pestaña de catálogo, buscador instantáneo y ficha detallada de droids."""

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

        self._selected_droid_id: str | None = None
        self._row_buttons: dict[str, ctk.CTkFrame] = {}
        self._filter_after_id: str | None = None

        self.grid_columnconfigure(0, weight=5, minsize=280)
        self.grid_columnconfigure(1, weight=6, minsize=340)
        self.grid_rowconfigure(1, weight=1)

        self._build_filters_bar()
        self._build_list_pane()
        self._build_detail_pane()
        self.refresh()

    def _build_filters_bar(self) -> None:
        bar = ctk.CTkFrame(self, fg_color=COLORS["bg_panel"], border_width=1, border_color=COLORS["border"], corner_radius=10)
        bar.grid(row=0, column=0, columnspan=2, sticky="ew", padx=4, pady=(2, 8))
        bar.grid_columnconfigure(0, weight=1)

        self.search_var = ctk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._schedule_filter())

        search_entry = ctk.CTkEntry(
            bar,
            textvariable=self.search_var,
            placeholder_text="Buscar droid en inglés (ej. Mouse Droid, R2-D2, XONK) o habilidad...",
            fg_color=COLORS["bg_input"],
            border_color=COLORS["border"],
            text_color=COLORS["text_primary"],
            height=34,
        )
        search_entry.grid(row=0, column=0, sticky="ew", padx=(10, 6), pady=10)

        clear_btn = ctk.CTkButton(
            bar,
            text="Limpiar",
            width=70,
            height=34,
            fg_color=COLORS["bg_card"],
            hover_color=COLORS["bg_card_hover"],
            command=self._clear_filters,
        )
        clear_btn.grid(row=0, column=1, padx=(0, 8), pady=10)

        self.category_var = ctk.StringVar(value="Todas")
        self.category_menu = ctk.CTkOptionMenu(
            bar,
            variable=self.category_var,
            values=["Todas"],
            width=140,
            height=34,
            fg_color=COLORS["bg_card"],
            button_color=COLORS["accent"],
            command=lambda _: self._populate_list(),
        )
        self.category_menu.grid(row=0, column=2, padx=(0, 6), pady=10)

        self.rarity_var = ctk.StringVar(value="Todas")
        self.rarity_menu = ctk.CTkOptionMenu(
            bar,
            variable=self.rarity_var,
            values=["Todas"],
            width=130,
            height=34,
            fg_color=COLORS["bg_card"],
            button_color=COLORS["accent"],
            command=lambda _: self._populate_list(),
        )
        self.rarity_menu.grid(row=0, column=3, padx=(0, 6), pady=10)

        self.status_var = ctk.StringVar(value="Todos")
        status_menu = ctk.CTkOptionMenu(
            bar,
            variable=self.status_var,
            values=["Todos", "Desbloqueados", "Pendientes", "En Rebirths", "Fusiones"],
            width=135,
            height=34,
            fg_color=COLORS["bg_card"],
            button_color=COLORS["accent"],
            command=lambda _: self._populate_list(),
        )
        status_menu.grid(row=0, column=4, padx=(0, 10), pady=10)

    def _build_list_pane(self) -> None:
        container = ctk.CTkFrame(self, fg_color=COLORS["bg_panel"], border_width=1, border_color=COLORS["border"], corner_radius=10)
        container.grid(row=1, column=0, sticky="nsew", padx=(4, 6), pady=(0, 4))
        container.grid_rowconfigure(1, weight=1)
        container.grid_columnconfigure(0, weight=1)

        self.count_label = ctk.CTkLabel(
            container,
            text="Mostrando 0 droids",
            text_color=COLORS["text_secondary"],
            font=ctk.CTkFont(size=12, weight="bold"),
            anchor="w",
        )
        self.count_label.grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 4))

        self.list_scroll = ctk.CTkScrollableFrame(container, fg_color="transparent")
        self.list_scroll.grid(row=1, column=0, sticky="nsew", padx=6, pady=(0, 8))
        self.list_scroll.grid_columnconfigure(0, weight=1)

    def _build_detail_pane(self) -> None:
        self.detail_scroll = ctk.CTkScrollableFrame(
            self,
            fg_color=COLORS["bg_panel"],
            border_width=1,
            border_color=COLORS["border"],
            corner_radius=10,
        )
        self.detail_scroll.grid(row=1, column=1, sticky="nsew", padx=(6, 4), pady=(0, 4))
        self.detail_scroll.grid_columnconfigure(0, weight=1)

    def _schedule_filter(self) -> None:
        if self._filter_after_id is not None:
            self.after_cancel(self._filter_after_id)
        self._filter_after_id = self.after(120, self._populate_list)

    def _clear_filters(self) -> None:
        self.search_var.set("")
        self.category_var.set("Todas")
        self.rarity_var.set("Todas")
        self.status_var.set("Todos")
        self._populate_list()

    def refresh(self) -> None:
        """Sincroniza opciones de filtros, listado y ficha activa tras cambios de datos o estado."""
        data = self._get_data()
        categories = ["Todas"] + sorted({d.category for d in data.droids})
        rarities = ["Todas"] + [r for r in ("Común", "Raro", "Épico", "Legendario", "Mítico", "Icónico") if any(d.rarity == r for d in data.droids)]
        self.category_menu.configure(values=categories)
        self.rarity_menu.configure(values=rarities)
        if self.category_var.get() not in categories:
            self.category_var.set("Todas")
        if self.rarity_var.get() not in rarities:
            self.rarity_var.set("Todas")

        self._populate_list()

    def _filtered_droids(self) -> list[Droid]:
        data = self._get_data()
        state = self._get_state()
        query = self.search_var.get().strip().lower()
        cat = self.category_var.get()
        rar = self.rarity_var.get()
        status = self.status_var.get()

        results: list[Droid] = []
        for d in data.droids:
            if cat != "Todas" and d.category != cat:
                continue
            if rar != "Todas" and d.rarity != rar:
                continue

            unlocked = state.unlocked_tiers.get(d.id, "locked") != "locked"
            if status == "Desbloqueados" and not unlocked:
                continue
            if status == "Pendientes" and unlocked:
                continue
            if status == "En Rebirths" and not d.required_in_rebirths:
                continue
            if status == "Fusiones" and not d.fusion_recipe:
                continue

            if query:
                haystack = " ".join(
                    [
                        d.name,
                        d.category,
                        d.rarity,
                        d.role_bonus,
                        d.tips,
                        d.unlock_method,
                        " ".join(d.fusion_recipe),
                    ]
                ).lower()
                if query not in haystack:
                    continue

            results.append(d)
        return results

    def _populate_list(self) -> None:
        for child in self.list_scroll.winfo_children():
            child.destroy()
        self._row_buttons.clear()

        data = self._get_data()
        state = self._get_state()
        droids = self._filtered_droids()
        self.count_label.configure(text=f"Mostrando {len(droids)} de {len(data.droids)} droids")

        if not droids:
            empty = ctk.CTkLabel(
                self.list_scroll,
                text="No hay droids que coincidan con el filtro actual.",
                text_color=COLORS["text_muted"],
                pady=24,
            )
            empty.grid(row=0, column=0, sticky="ew")
            self._render_detail(None)
            return

        if self._selected_droid_id not in {d.id for d in droids}:
            self._selected_droid_id = droids[0].id

        for idx, droid in enumerate(droids):
            tier_id = state.unlocked_tiers.get(droid.id, "locked")
            tier = data.tier_by_id(tier_id) if tier_id != "locked" else None
            badge = f"[{tier.name_es}]" if tier else "[Bloqueado]"
            rb_tag = f"  •  RB {', '.join(map(str, droid.required_in_rebirths))}" if droid.required_in_rebirths else ""
            fusion_tag = "  •  Fusión" if droid.is_fusion else ""
            inc_tag = f"+{droid.income_percent:g}%/s" if droid.income_percent > 0 else f"{format_credits(droid.base_income_per_sec)}/s"
            label_text = f"{droid.name}   {badge}\n{droid.category} • {droid.rarity}{fusion_tag}{rb_tag} • {inc_tag}"

            is_selected = droid.id == self._selected_droid_id

            row = ctk.CTkFrame(
                self.list_scroll,
                fg_color=COLORS["bg_card_hover"] if is_selected else COLORS["bg_card"],
                border_width=1,
                border_color=COLORS["accent"] if is_selected else COLORS["border"],
                corner_radius=8,
                height=64,
            )
            row.grid(row=idx, column=0, sticky="ew", padx=4, pady=3)
            row.grid_propagate(False)
            row.grid_columnconfigure(1, weight=1)

            photo = get_droid_image(droid.id, ROW_IMAGE_SIZE)
            if photo is not None:
                thumb = ctk.CTkLabel(row, image=photo, text="", width=ROW_IMAGE_SIZE)
                thumb.grid(row=0, column=0, padx=(8, 2), pady=8)
                thumb.configure(cursor="hand2")
                thumb.bind("<Button-1>", lambda _event, did=droid.id: self._select_droid(did))

            btn = ctk.CTkButton(
                row,
                text=label_text,
                anchor="w",
                height=56,
                corner_radius=6,
                fg_color="transparent",
                hover_color=COLORS["bg_card_hover"],
                text_color=COLORS["text_primary"] if tier else COLORS["text_secondary"],
                font=ctk.CTkFont(size=13, weight="bold" if tier else "normal"),
                command=lambda did=droid.id: self._select_droid(did),
            )
            btn.grid(row=0, column=1, sticky="ew", padx=(4, 8), pady=4)
            self._row_buttons[droid.id] = row

        selected = data.droid_by_id(self._selected_droid_id) if self._selected_droid_id else None
        self._render_detail(selected)

    def _select_droid(self, droid_id: str) -> None:
        self._selected_droid_id = droid_id
        for did, btn in self._row_buttons.items():
            selected = did == droid_id
            btn.configure(
                fg_color=COLORS["bg_card_hover"] if selected else COLORS["bg_card"],
                border_color=COLORS["accent"] if selected else COLORS["border"],
            )
        droid = self._get_data().droid_by_id(droid_id)
        self._render_detail(droid)

    def _render_detail(self, droid: Droid | None) -> None:
        for child in self.detail_scroll.winfo_children():
            child.destroy()

        if droid is None:
            ctk.CTkLabel(
                self.detail_scroll,
                text="Selecciona un droid del catálogo para ver su ficha detallada.",
                text_color=COLORS["text_muted"],
                pady=40,
            ).grid(row=0, column=0, sticky="ew", padx=16)
            return

        data = self._get_data()
        state = self._get_state()

        # Encabezado con nombre propio en inglés y badges en español
        header = ctk.CTkFrame(self.detail_scroll, fg_color=COLORS["bg_card"], corner_radius=10, border_width=1, border_color=COLORS["border"])
        header.grid(row=0, column=0, sticky="ew", padx=12, pady=(12, 8))
        header.grid_columnconfigure(1, weight=1)

        photo = get_droid_image(droid.id, DETAIL_IMAGE_SIZE)
        if photo is not None:
            ctk.CTkLabel(
                header,
                image=photo,
                text="",
                width=DETAIL_IMAGE_SIZE,
                height=DETAIL_IMAGE_SIZE,
            ).grid(row=0, column=0, rowspan=2, sticky="w", padx=(14, 8), pady=12)

        ctk.CTkLabel(
            header,
            text=droid.name,
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color=COLORS["text_primary"],
            anchor="w",
        ).grid(row=0, column=1, sticky="w", padx=(0, 14), pady=(12, 4))

        badges_row = ctk.CTkFrame(header, fg_color="transparent")
        badges_row.grid(row=1, column=1, sticky="w", padx=(0, 14), pady=(0, 12))

        self._make_badge(badges_row, droid.rarity, RARITY_COLORS.get(droid.rarity, COLORS["accent"])).pack(side="left", padx=(0, 6))
        self._make_badge(badges_row, droid.category, CATEGORY_COLORS.get(droid.category, COLORS["text_secondary"])).pack(side="left", padx=(0, 6))
        if droid.is_fusion:
            self._make_badge(badges_row, "Fusión", "#C084FC").pack(side="left", padx=(0, 6))
        self._make_badge(badges_row, f"Rebirth mín.: {droid.min_rebirth}", COLORS["text_secondary"]).pack(side="left")

        # Controles interactivos de progreso del jugador
        progress_card = ctk.CTkFrame(self.detail_scroll, fg_color=COLORS["bg_card"], corner_radius=10, border_width=1, border_color=COLORS["border"])
        progress_card.grid(row=1, column=0, sticky="ew", padx=12, pady=6)
        progress_card.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            progress_card,
            text="Tu progreso con este droid:",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=COLORS["accent"],
        ).grid(row=0, column=0, columnspan=2, sticky="w", padx=14, pady=(10, 6))

        ctk.CTkLabel(progress_card, text="Variante desbloqueada:", text_color=COLORS["text_secondary"]).grid(
            row=1, column=0, sticky="w", padx=14, pady=6
        )

        tier_options = ["Bloqueado"] + [t.name_es for t in data.material_tiers]
        current_tier_id = state.unlocked_tiers.get(droid.id, "locked")
        current_tier = data.tier_by_id(current_tier_id) if current_tier_id != "locked" else None
        tier_var = ctk.StringVar(value=current_tier.name_es if current_tier else "Bloqueado")

        def on_tier_change(choice: str) -> None:
            if choice == "Bloqueado":
                state.unlocked_tiers.pop(droid.id, None)
            else:
                matched = next((t for t in data.material_tiers if t.name_es == choice), None)
                if matched:
                    state.unlocked_tiers[droid.id] = matched.id
            self._on_state_changed("catalog")
            self._populate_list()

        ctk.CTkOptionMenu(
            progress_card,
            variable=tier_var,
            values=tier_options,
            fg_color=COLORS["bg_input"],
            button_color=COLORS["accent"],
            command=on_tier_change,
        ).grid(row=1, column=1, sticky="ew", padx=14, pady=6)

        active_var = ctk.BooleanVar(value=state.active_droids.get(droid.id, True))

        def on_active_toggle() -> None:
            state.active_droids[droid.id] = bool(active_var.get())
            self._on_state_changed("catalog")

        ctk.CTkSwitch(
            progress_card,
            text="Desplegado en base / ranura activa (cuenta para ingresos y Rebirth)",
            variable=active_var,
            progress_color=COLORS["success"],
            command=on_active_toggle,
        ).grid(row=2, column=0, columnspan=2, sticky="w", padx=14, pady=(4, 12))

        # Ficha de detalles en español
        info_card = ctk.CTkFrame(self.detail_scroll, fg_color=COLORS["bg_card"], corner_radius=10, border_width=1, border_color=COLORS["border"])
        info_card.grid(row=2, column=0, sticky="ew", padx=12, pady=6)
        info_card.grid_columnconfigure(1, weight=1)

        rb_text = ", ".join(f"Rebirth {r}" for r in droid.required_in_rebirths) if droid.required_in_rebirths else "Ninguno obligatorio"
        rows = [
            ("Ranura ideal", droid.slot_type),
            ("Cómo conseguirlo", droid.unlock_method),
            ("Bonificación de rol", droid.role_bonus or "Sin descripción registrada."),
            ("Requerido en", rb_text),
            ("Consejo táctico", droid.tips or "—"),
        ]
        for r_idx, (label, val) in enumerate(rows):
            ctk.CTkLabel(
                info_card,
                text=f"{label}:",
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color=COLORS["text_secondary"],
                anchor="nw",
            ).grid(row=r_idx, column=0, sticky="nw", padx=(14, 10), pady=6)
            ctk.CTkLabel(
                info_card,
                text=val,
                text_color=COLORS["text_primary"],
                anchor="w",
                justify="left",
                wraplength=360,
            ).grid(row=r_idx, column=1, sticky="ew", padx=(0, 14), pady=6)

        # Receta de fusión si aplica
        next_row = 3
        if droid.fusion_recipe:
            fusion_card = ctk.CTkFrame(self.detail_scroll, fg_color=COLORS["bg_card"], corner_radius=10, border_width=1, border_color=COLORS["border"])
            fusion_card.grid(row=next_row, column=0, sticky="ew", padx=12, pady=6)
            fusion_card.grid_columnconfigure(0, weight=1)
            next_row += 1

            ctk.CTkLabel(
                fusion_card,
                text="Receta de Fusión (3 droids):",
                font=ctk.CTkFont(size=13, weight="bold"),
                text_color="#C084FC",
                anchor="w",
            ).grid(row=0, column=0, sticky="w", padx=14, pady=(10, 4))

            for idx, ing_name in enumerate(droid.fusion_recipe, start=1):
                ing_droid = data.droid_by_name(ing_name)
                ing_unlocked = False
                ing_tier_txt = "Bloqueado"
                if ing_droid is not None:
                    tid = state.unlocked_tiers.get(ing_droid.id, "locked")
                    t_obj = data.tier_by_id(tid) if tid != "locked" else None
                    if t_obj is not None:
                        ing_unlocked = True
                        ing_tier_txt = t_obj.name_es
                mark = "✓" if ing_unlocked else "✕"
                color = COLORS["success"] if ing_unlocked else COLORS["warning"]
                ctk.CTkLabel(
                    fusion_card,
                    text=f"  {mark}  {ing_name}  ({ing_tier_txt})",
                    text_color=color,
                    anchor="w",
                ).grid(row=idx, column=0, sticky="w", padx=14, pady=2)

            ctk.CTkLabel(
                fusion_card,
                text="Nota: La calidad resultante será la del ingrediente de menor variante.",
                font=ctk.CTkFont(size=11),
                text_color=COLORS["text_muted"],
                anchor="w",
            ).grid(row=len(droid.fusion_recipe) + 1, column=0, sticky="w", padx=14, pady=(4, 10))

        # Tabla de variantes (Costos e Ingresos/s)
        tiers_card = ctk.CTkFrame(self.detail_scroll, fg_color=COLORS["bg_card"], corner_radius=10, border_width=1, border_color=COLORS["border"])
        tiers_card.grid(row=next_row, column=0, sticky="ew", padx=12, pady=(6, 12))
        tiers_card.grid_columnconfigure((0, 1, 2), weight=1)

        ctk.CTkLabel(
            tiers_card,
            text="Proyección por variante (con tu multiplicador global):",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=COLORS["gold"],
            anchor="w",
        ).grid(row=0, column=0, columnspan=3, sticky="w", padx=14, pady=(10, 6))

        headers = ("Variante", "Costo est.", "Ingreso/s est.")
        for col, h in enumerate(headers):
            ctk.CTkLabel(
                tiers_card,
                text=h,
                font=ctk.CTkFont(size=11, weight="bold"),
                text_color=COLORS["text_muted"],
                anchor="w",
            ).grid(row=1, column=col, sticky="w", padx=14, pady=(0, 4))

        for t_idx, tier in enumerate(data.material_tiers, start=2):
            cost_val = get_droid_tier_cost(droid, tier)
            inc_val = get_droid_income(
                droid,
                tier,
                global_multiplier=state.global_multiplier,
                apply_slot_bonus=state.slot_bonus_enabled,
            )
            cost_str = "Evento / Cristales Nova" if droid.base_cost <= 0 else f"{format_credits(cost_val)} cr"
            if droid.income_percent > 0:
                inc_str = f"+{droid.income_percent * tier.income_multiplier:g}%/s"
            else:
                inc_str = f"{format_credits(inc_val)} /s"

            ctk.CTkLabel(tiers_card, text=tier.name_es, text_color=tier.color, font=ctk.CTkFont(weight="bold"), anchor="w").grid(
                row=t_idx, column=0, sticky="w", padx=14, pady=3
            )
            ctk.CTkLabel(tiers_card, text=cost_str, text_color=COLORS["text_primary"], anchor="w").grid(
                row=t_idx, column=1, sticky="w", padx=14, pady=3
            )
            ctk.CTkLabel(tiers_card, text=inc_str, text_color=COLORS["success"], anchor="w").grid(
                row=t_idx, column=2, sticky="w", padx=14, pady=3
            )

        ctk.CTkLabel(tiers_card, text="", height=6).grid(row=len(data.material_tiers) + 2, column=0)

    def _make_badge(self, parent: ctk.CTkBaseClass, text: str, color: str) -> ctk.CTkLabel:
        return ctk.CTkLabel(
            parent,
            text=f" {text} ",
            fg_color=COLORS["bg_input"],
            text_color=color,
            corner_radius=6,
            font=ctk.CTkFont(size=11, weight="bold"),
            padx=6,
            pady=2,
        )
