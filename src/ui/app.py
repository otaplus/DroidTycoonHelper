from __future__ import annotations

import os
from tkinter import messagebox

import customtkinter as ctk

from src.data_loader import DataLoadError, load_game_data
from src.economy import compute_economy_summary
from src.models import GameData, UserState, format_credits
from src.state_manager import StateManager
from src.ui.calculator_tab import CalculatorTab
from src.ui.catalog_tab import CatalogTab
from src.ui.guide_tab import GuideTab
from src.ui.theme import COLORS


class DroidTycoonApp(ctk.CTk):
    """Ventana principal de Droid Tycoon Helper (estilo gaming, tema oscuro, en español)."""

    FULL_GEOMETRY = "1160x760"
    COMPACT_GEOMETRY = "520x700"

    def __init__(self) -> None:
        super().__init__()

        ctk.set_appearance_mode("dark")
        self.configure(fg_color=COLORS["bg_main"])
        self.title("Droid Tycoon Helper — Compañero en Español")
        self.minsize(460, 560)

        self.state_manager = StateManager()
        self.user_state: UserState = self.state_manager.load()
        self.game_data, self.data_dir = load_game_data()

        self._apply_window_preferences()
        self._build_header()
        self._build_tabs()
        self._build_footer()
        self._update_hud_summary()

    def _get_data(self) -> GameData:
        return self.game_data

    def _get_state(self) -> UserState:
        return self.user_state

    def _apply_window_preferences(self) -> None:
        self.geometry(self.COMPACT_GEOMETRY if self.user_state.compact_mode else self.FULL_GEOMETRY)
        self.attributes("-topmost", self.user_state.always_on_top)
        self.attributes("-alpha", self.user_state.opacity)

    def _build_header(self) -> None:
        header = ctk.CTkFrame(
            self,
            fg_color=COLORS["bg_panel"],
            border_width=1,
            border_color=COLORS["border"],
            corner_radius=10,
        )
        header.pack(fill="x", padx=10, pady=(10, 6))

        left = ctk.CTkFrame(header, fg_color="transparent")
        left.pack(side="left", padx=12, pady=8)

        ctk.CTkLabel(
            left,
            text="DROID TYCOON HELPER",
            font=ctk.CTkFont(size=17, weight="bold"),
            text_color=COLORS["accent"],
        ).pack(anchor="w")

        self.hud_label = ctk.CTkLabel(
            left,
            text="",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=COLORS["gold"],
        )
        self.hud_label.pack(anchor="w")

        right = ctk.CTkFrame(header, fg_color="transparent")
        right.pack(side="right", padx=10, pady=8)

        self.topmost_var = ctk.BooleanVar(value=self.user_state.always_on_top)
        ctk.CTkSwitch(
            right,
            text="Siempre visible",
            variable=self.topmost_var,
            progress_color=COLORS["accent"],
            command=self._toggle_topmost,
        ).pack(side="left", padx=8)

        ctk.CTkLabel(right, text="Opacidad:", text_color=COLORS["text_secondary"], font=ctk.CTkFont(size=12)).pack(
            side="left", padx=(6, 4)
        )
        self.opacity_slider = ctk.CTkSlider(
            right,
            from_=0.60,
            to=1.0,
            number_of_steps=20,
            width=85,
            progress_color=COLORS["accent"],
            command=self._on_opacity_change,
        )
        self.opacity_slider.set(self.user_state.opacity)
        self.opacity_slider.pack(side="left", padx=(0, 8))

        self.compact_var = ctk.BooleanVar(value=self.user_state.compact_mode)
        ctk.CTkSwitch(
            right,
            text="Modo compacto",
            variable=self.compact_var,
            progress_color=COLORS["gold"],
            command=self._toggle_compact,
        ).pack(side="left", padx=8)

        ctk.CTkButton(
            right,
            text="Carpeta datos",
            width=105,
            height=30,
            fg_color=COLORS["bg_card"],
            hover_color=COLORS["bg_card_hover"],
            command=self._open_data_dir,
        ).pack(side="left", padx=(6, 4))

        ctk.CTkButton(
            right,
            text="Recargar JSON",
            width=105,
            height=30,
            fg_color=COLORS["bg_card"],
            hover_color=COLORS["bg_card_hover"],
            command=self._reload_data,
        ).pack(side="left", padx=(4, 2))

    def _build_tabs(self) -> None:
        self.tabview = ctk.CTkTabview(
            self,
            fg_color="transparent",
            segmented_button_fg_color=COLORS["bg_panel"],
            segmented_button_selected_color=COLORS["accent"],
            segmented_button_selected_hover_color=COLORS["accent_hover"],
            segmented_button_unselected_color=COLORS["bg_card"],
            segmented_button_unselected_hover_color=COLORS["bg_card_hover"],
            text_color=COLORS["text_primary"],
        )
        self.tabview.pack(fill="both", expand=True, padx=10, pady=2)

        tab_catalog = self.tabview.add("Catálogo de Droids")
        tab_calc = self.tabview.add("Calculadora y Economía")
        tab_guide = self.tabview.add("Guía y Checklist")

        self.catalog_tab = CatalogTab(tab_catalog, self._get_data, self._get_state, self._handle_state_changed)
        self.catalog_tab.pack(fill="both", expand=True)

        self.calculator_tab = CalculatorTab(tab_calc, self._get_data, self._get_state, self._handle_state_changed)
        self.calculator_tab.pack(fill="both", expand=True)

        self.guide_tab = GuideTab(tab_guide, self._get_data, self._get_state, self._handle_state_changed)
        self.guide_tab.pack(fill="both", expand=True)

    def _build_footer(self) -> None:
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.pack(fill="x", padx=14, pady=(2, 8))

        info_text = f"Datos editables: {self.data_dir}   |   Progreso guardado en: {self.state_manager.state_path}"
        self.footer_lbl = ctk.CTkLabel(
            footer,
            text=info_text,
            text_color=COLORS["text_muted"],
            font=ctk.CTkFont(size=11),
            anchor="w",
        )
        self.footer_lbl.pack(side="left")

    def _handle_state_changed(self, source: str = "other") -> None:
        self.state_manager.save(self.user_state)
        self._update_hud_summary()
        if source not in ("catalog", "crit", "guide_toggle"):
            self.catalog_tab.refresh()
        if source not in ("crit", "guide_toggle"):
            self.calculator_tab.refresh()
        if source == "guide_toggle":
            self.guide_tab.update_progress_only()
        elif source != "crit":
            self.guide_tab.refresh()

    def _update_hud_summary(self) -> None:
        summary = compute_economy_summary(self.game_data, self.user_state)
        self.hud_label.configure(
            text=(
                f"Droids: {summary.unlocked_count}/{summary.total_droids}  •  "
                f"Ingresos: {format_credits(summary.income_per_sec)}/s ({format_credits(summary.income_per_hour)}/h)"
            )
        )

    def _toggle_topmost(self) -> None:
        self.user_state.always_on_top = bool(self.topmost_var.get())
        self.attributes("-topmost", self.user_state.always_on_top)
        self.state_manager.save(self.user_state)

    def _on_opacity_change(self, value: float) -> None:
        self.user_state.opacity = round(float(value), 2)
        self.attributes("-alpha", self.user_state.opacity)
        self.state_manager.save(self.user_state)

    def _toggle_compact(self) -> None:
        self.user_state.compact_mode = bool(self.compact_var.get())
        self.geometry(self.COMPACT_GEOMETRY if self.user_state.compact_mode else self.FULL_GEOMETRY)
        self.state_manager.save(self.user_state)

    def _open_data_dir(self) -> None:
        try:
            os.startfile(str(self.data_dir))
        except OSError as exc:
            messagebox.showerror("Error al abrir carpeta", f"No se pudo abrir la carpeta de datos:\n{exc}")

    def _reload_data(self) -> None:
        try:
            new_data, resolved_dir = load_game_data(self.data_dir)
        except DataLoadError as exc:
            messagebox.showerror("Error en archivos JSON", str(exc))
            return

        self.game_data = new_data
        self.data_dir = resolved_dir
        self.catalog_tab.refresh()
        self.calculator_tab.refresh()
        self.guide_tab.refresh()
        self._update_hud_summary()
        messagebox.showinfo("Datos recargados", f"Se recargaron {len(new_data.droids)} droids desde:\n{self.data_dir}")
