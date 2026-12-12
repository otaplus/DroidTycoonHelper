from __future__ import annotations

from typing import Callable

import customtkinter as ctk

from src.models import GameData, UserState, format_credits
from src.ui.theme import COLORS


class GuideTab(ctk.CTkScrollableFrame):
    """Pestaña de guía paso a paso, checklist interactivo y tabla de Rebirths."""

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
        self.progress_label: ctk.CTkLabel | None = None
        self.progress_bar: ctk.CTkProgressBar | None = None
        self.refresh()

    def update_progress_only(self) -> None:
        """Actualiza el contador y la barra superior sin reconstruir los checkboxes."""
        data = self._get_data()
        state = self._get_state()
        all_items = [item for phase in data.checklist_phases for item in phase.items]
        done_count = sum(1 for item in all_items if state.checklist_done.get(item.id, False))
        total_count = len(all_items)
        ratio = (done_count / total_count) if total_count else 0.0
        if self.progress_label is not None:
            self.progress_label.configure(
                text=f"Progreso de Guía y Checklist: {done_count} / {total_count} hitos completados ({ratio * 100:.0f}%)"
            )
        if self.progress_bar is not None:
            self.progress_bar.set(ratio)

    def refresh(self) -> None:
        """Renderiza las fases del checklist, consejos rápidos y tabla de Rebirths."""
        for child in self.winfo_children():
            child.destroy()

        data = self._get_data()
        state = self._get_state()

        all_items = [item for phase in data.checklist_phases for item in phase.items]
        done_count = sum(1 for item in all_items if state.checklist_done.get(item.id, False))
        total_count = len(all_items)
        ratio = (done_count / total_count) if total_count else 0.0

        # Barra de progreso general
        header = ctk.CTkFrame(self, fg_color=COLORS["bg_panel"], border_width=1, border_color=COLORS["border"], corner_radius=10)
        header.grid(row=0, column=0, sticky="ew", padx=6, pady=(2, 10))
        header.grid_columnconfigure(0, weight=1)

        self.progress_label = ctk.CTkLabel(
            header,
            text=f"Progreso de Guía y Checklist: {done_count} / {total_count} hitos completados ({ratio * 100:.0f}%)",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=COLORS["accent"],
            anchor="w",
        )
        self.progress_label.grid(row=0, column=0, sticky="w", padx=14, pady=(10, 6))

        self.progress_bar = ctk.CTkProgressBar(header, progress_color=COLORS["success"], fg_color=COLORS["bg_input"], height=12)
        self.progress_bar.set(ratio)
        self.progress_bar.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 12))

        row_cursor = 1
        for phase in data.checklist_phases:
            phase_done = sum(1 for it in phase.items if state.checklist_done.get(it.id, False))
            card = ctk.CTkFrame(self, fg_color=COLORS["bg_panel"], border_width=1, border_color=COLORS["border"], corner_radius=10)
            card.grid(row=row_cursor, column=0, sticky="ew", padx=6, pady=6)
            card.grid_columnconfigure(0, weight=1)
            row_cursor += 1

            ctk.CTkLabel(
                card,
                text=f"{phase.title}  ({phase_done}/{len(phase.items)})",
                font=ctk.CTkFont(size=14, weight="bold"),
                text_color=COLORS["gold"] if phase_done < len(phase.items) else COLORS["success"],
                anchor="w",
            ).grid(row=0, column=0, sticky="w", padx=14, pady=(10, 2))

            if phase.description:
                ctk.CTkLabel(
                    card,
                    text=phase.description,
                    text_color=COLORS["text_secondary"],
                    font=ctk.CTkFont(size=12),
                    anchor="w",
                    wraplength=880,
                    justify="left",
                ).grid(row=1, column=0, sticky="w", padx=14, pady=(0, 8))

            for idx, item in enumerate(phase.items, start=2):
                item_box = ctk.CTkFrame(card, fg_color=COLORS["bg_card"], corner_radius=8)
                item_box.grid(row=idx, column=0, sticky="ew", padx=14, pady=3)
                item_box.grid_columnconfigure(0, weight=1)

                var = ctk.BooleanVar(value=state.checklist_done.get(item.id, False))

                def toggle_item(iid: str = item.id, v: ctk.BooleanVar = var) -> None:
                    state.checklist_done[iid] = bool(v.get())
                    self._on_state_changed("guide_toggle")

                cb = ctk.CTkCheckBox(
                    item_box,
                    text=item.text,
                    variable=var,
                    checkbox_width=20,
                    checkbox_height=20,
                    fg_color=COLORS["success"],
                    hover_color=COLORS["accent"],
                    text_color=COLORS["text_primary"],
                    font=ctk.CTkFont(size=12, weight="bold"),
                    command=toggle_item,
                )
                cb.grid(row=0, column=0, sticky="w", padx=10, pady=(8, 2))

                if item.note:
                    ctk.CTkLabel(
                        item_box,
                        text=f"↳ {item.note}",
                        text_color=COLORS["text_muted"],
                        font=ctk.CTkFont(size=11),
                        anchor="w",
                        justify="left",
                        wraplength=840,
                    ).grid(row=1, column=0, sticky="w", padx=(36, 10), pady=(0, 8))

            ctk.CTkLabel(card, text="", height=4).grid(row=len(phase.items) + 2, column=0)

        # Tabla rápida de Rebirths
        rb_card = ctk.CTkFrame(self, fg_color=COLORS["bg_panel"], border_width=1, border_color=COLORS["border"], corner_radius=10)
        rb_card.grid(row=row_cursor, column=0, sticky="ew", padx=6, pady=6)
        rb_card.grid_columnconfigure(0, weight=1)
        row_cursor += 1

        ctk.CTkLabel(
            rb_card,
            text="Referencia Rápida de Rebirths (Ruta Principal)",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=COLORS["accent"],
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=14, pady=(12, 8))

        for r_idx, rb in enumerate(data.rebirths, start=1):
            reqs_str = ", ".join(
                f"{req.droid} ({(data.tier_by_id(req.tier_id).name_es if data.tier_by_id(req.tier_id) else req.tier_id)})"
                for req in rb.requirements
            )
            line = ctk.CTkFrame(rb_card, fg_color=COLORS["bg_card"], corner_radius=8)
            line.grid(row=r_idx, column=0, sticky="ew", padx=14, pady=3)
            line.grid_columnconfigure(1, weight=1)

            ctk.CTkLabel(
                line,
                text=f"{rb.title}  •  {format_credits(rb.credit_cost)} cr",
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color=COLORS["gold"],
                width=220,
                anchor="w",
            ).grid(row=0, column=0, sticky="w", padx=10, pady=6)

            ctk.CTkLabel(
                line,
                text=f"Droids: {reqs_str}  |  {rb.reward}",
                text_color=COLORS["text_primary"],
                anchor="w",
                justify="left",
                wraplength=650,
            ).grid(row=0, column=1, sticky="w", padx=10, pady=6)

        ctk.CTkLabel(rb_card, text="", height=4).grid(row=len(data.rebirths) + 1, column=0)

        # Consejos rápidos
        if data.quick_tips:
            tips_card = ctk.CTkFrame(self, fg_color=COLORS["bg_panel"], border_width=1, border_color=COLORS["border"], corner_radius=10)
            tips_card.grid(row=row_cursor, column=0, sticky="ew", padx=6, pady=(6, 12))
            tips_card.grid_columnconfigure(0, weight=1)

            ctk.CTkLabel(
                tips_card,
                text="Reglas Clave de Droid Tycoon",
                font=ctk.CTkFont(size=14, weight="bold"),
                text_color=COLORS["success"],
                anchor="w",
            ).grid(row=0, column=0, sticky="w", padx=14, pady=(10, 6))

            for t_idx, tip in enumerate(data.quick_tips, start=1):
                ctk.CTkLabel(
                    tips_card,
                    text=f"• {tip}",
                    text_color=COLORS["text_secondary"],
                    anchor="w",
                    justify="left",
                    wraplength=880,
                ).grid(row=t_idx, column=0, sticky="w", padx=14, pady=2)

            ctk.CTkLabel(tips_card, text="", height=6).grid(row=len(data.quick_tips) + 1, column=0)
