import tkinter as tk
from tkinter import ttk
from typing import Dict, List, Optional, Tuple

import argparse
import threading

from automate_ros2 import AutomateConvoyeur
from montrac_logique import (
    SupervisionMontrac,
    TRONCONS,
    Navette,
)

# ================= Coordonnées graphiques du synoptique =================
CAPTEURS_POSE: List[Tuple[str, str, int, int, str]] = [
    ("PS22", "T1_P1",     165, 82,  "PS"),
    ("PS2",  "T3_P3",     210, 658, "PS"),
    ("PS21", "T2_P2",     265, 82,  "PS"),
    ("PS1",  "T0_GAUCHE", 125, 455, "PS"),
    ("PS4",  "T0_BAS",    325, 495, "PS"),
    ("PS3",  "T4_P4",     315, 658, "PS"),
    ("PS20", "T0_DROITE", 425, 312, "PS"),
    ("PS23", "T0_HAUT",   145, 312, "PS"),
    ("PS24", "T6_OUEST",  112, 185, "PS"),
    ("PS5",  "T8_BAS_D",  365, 558, "PS"),
    ("CP1",  "T3_P3",     125, 565, "CP"),
    ("CP9",  "T2_P2",     345, 185, "CP"),
    ("CPI1", "T3_P3",     155, 658, "CPI"),
    ("CPI2", "T4_P4",     265, 658, "CPI"),
    ("CPI7", "T2_P2",     315, 82,  "CPI"),
    ("CPI8", "T1_P1",     215, 82,  "CPI"),
]

CAPTEURS_REPERES: List[Tuple[str, int, int, str]] = [
    ("CP10", 335, 312, "CP"),
    ("CP2",  165, 495, "CP"),
    ("PS6",  425, 495, "PS"),
]

INDEXEURS_POSE: List[Tuple[str, str, str, int, int]] = [
    ("PI1", "CPI1", "T3_P3", 155, 642),
    ("PI2", "CPI2", "T4_P4", 265, 642),
    ("PI7", "CPI7", "T2_P2", 315, 98),
    ("PI8", "CPI8", "T1_P1", 215, 98),
]

STOPS_POSE: List[Tuple[str, str, int, int]] = [
    ("ST1",  "T0_GAUCHE", 125, 435),
    ("ST2",  "T3_P3",     210, 640),
    ("ST3",  "T4_P4",     315, 640),
    ("ST4",  "T0_BAS",    325, 477),
    ("ST5",  "T8_BAS_D",  365, 576),
    ("ST20", "T0_DROITE", 425, 294),
    ("ST21", "T2_P2",     265, 100),
    ("ST22", "T1_P1",     165, 100),
    ("ST23", "T0_HAUT",   145, 294),
    ("ST24", "T6_OUEST",  128, 185),
]

STOPS_REPERES: List[Tuple[str, int, int]] = [
    ("ST6", 425, 477),
]

AIGUILLAGES_POSE: List[Tuple[str, int, int, Optional[str], Optional[str], str, str, str, str]] = [
    ("A12", 112, 250, "D12D", "D12G", "D12D", "D12G", "V12", "D12"),
    ("A11", 375, 250, "D11D", "D11G", "D11D", "D11G", "V11", "D11"),
    ("A10", 475, 250, None,   None,   "D10D", "D10G", "V10", "D10"),
    ("A1",  112, 515, "D1D",  "D1G",  "D1D",  "D1G",  "V1",  "D1"),
    ("A2",  375, 515, "D2D",  "D2G",  "D2D",  "D2G",  "V2",  "D2"),
    ("A3",  475, 515, None,   None,   "D3D",  "D3G",  "V3",  "D3"),
]

ZONES_INDEXAGE: List[Tuple[int, int, int, int, str]] = [
    (155, 64,  235, 72,  "T1_P1"),
    (255, 64,  335, 72,  "T2_P2"),
    (155, 678, 235, 686, "T3_P3"),
    (255, 678, 335, 686, "T4_P4"),
]

ROBOTS_SCHEMA: List[Tuple[str, str, int, int]] = [
    ("ROBOT P1", "T1_P1", 195, 26),
    ("ROBOT P2", "T2_P2", 315, 26),
    ("ROBOT P3", "T3_P3", 195, 718),
    ("ROBOT P4", "T4_P4", 315, 718),
]

POS_NAVETTE_RAIL: Dict[str, Tuple[int, int]] = {
    "T0_HAUT":   (240, 250),
    "T0_GAUCHE": (112, 385),
    "T0_BAS":    (245, 515),
    "T0_DROITE": (435, 385),
    "T1_P1":     (195, 70),
    "T2_P2":     (295, 70),
    "T3_P3":     (195, 680),
    "T4_P4":     (295, 680),
    "T6_OUEST":  (112, 165),
    "T8_BAS_D":  (375, 595),
}

POS_ZONE_TRONCON: Dict[str, Tuple[int, int]] = {
    "T0_HAUT":   (240, 276),
    "T0_GAUCHE": (66,  385),
    "T0_BAS":    (245, 542),
    "T0_DROITE": (486, 385),
    "T1_P1":     (195, 128),
    "T2_P2":     (295, 128),
    "T3_P3":     (195, 608),
    "T4_P4":     (295, 608),
    "T6_OUEST":  (66,  165),
    "T8_BAS_D":  (425, 595),
}

COULEUR_CAPTEUR_TYPE: Dict[str, str] = {
    "PS":  "#e67e22",
    "CP":  "#f1c40f",
    "CPI": "#8e44ad",
}


class SynoptiqueMontracIHM:
    def __init__(self, root: tk.Tk, controleur: SupervisionMontrac):
        self.root = root
        self.ctrl = controleur
        self.running = True

        self.root.title(f"Supervision Montrac — FICTIF ROS 2 {self.ctrl.plc.namespace}")
        self.root.geometry("1520x880")
        self.root.configure(bg="#ffffff")

        self.pilotage_actif_var = tk.BooleanVar(value=False)
        self.attendre_confirm_aig_var = tk.BooleanVar(value=True)
        self.nav_selectionnee = tk.StringVar(value="NAV_1")
        self.troncon_selectionne = tk.StringVar(value="T2_P2")

        self.capteur_dots: Dict[str, int] = {}
        self.capteur_texts: Dict[str, int] = {}
        self.stop_dots: Dict[str, int] = {}
        self.pi_dots: Dict[str, int] = {}
        self.aig_ovals: Dict[str, int] = {}
        self.aig_pos_texts: Dict[str, int] = {}
        self.robot_boxes: Dict[str, Tuple[int, int]] = {}
        self.troncon_zones: Dict[str, Tuple[int, int]] = {}
        self.navette_items: Dict[str, List[int]] = {}
        self.vars_stops_ui: Dict[str, tk.StringVar] = {}
        self.vars_pi_ui: Dict[str, tk.StringVar] = {}
        self.vars_aig_ui: Dict[str, tk.StringVar] = {}
        self.lbls_aig_retour: Dict[str, tk.Label] = {}

        self._construire_ui()
        self._dessiner_pose_complete()
        self._rafraichir_ui()

    def _sync_flags_ui(self):
        with self.ctrl._lock:
            self.ctrl.pilotage_actif = bool(self.pilotage_actif_var.get()) and self.ctrl.plc.connected
            self.ctrl.attendre_confirm_aig = True
            self.attendre_confirm_aig_var.set(True)

    def _construire_ui(self):
        top = tk.Frame(self.root, bg="#f4f6f8", pady=6, padx=12)
        top.pack(fill=tk.X)

        self.lbl_status = tk.Label(
            top, text="DECONNECTE", bg="#c0392b", fg="white",
            font=("Segoe UI", 9, "bold"), padx=10, pady=3
        )
        self.lbl_status.pack(side=tk.LEFT)

        tk.Checkbutton(
            top, text="Pilotage actif", variable=self.pilotage_actif_var,
            command=self._sync_flags_ui,
            bg="#f4f6f8", fg="#111111", font=("Segoe UI", 9, "bold")
        ).pack(side=tk.LEFT, padx=10)

        tk.Checkbutton(
            top, text="Verifier aiguillages (DiD/DiG)", variable=self.attendre_confirm_aig_var,
            command=self._sync_flags_ui,
            bg="#f4f6f8", fg="#1f618d", font=("Segoe UI", 8, "bold")
        ).pack(side=tk.LEFT, padx=6)

        self.lbl_info = tk.Label(
            top,
            text="Corridor STi continu | ST1 libre (zero arret PS1) | Anticipation A1 des PS23/PS24",
            bg="#f4f6f8", fg="#2c3e50", font=("Segoe UI", 9, "bold")
        )
        self.lbl_info.pack(side=tk.LEFT, padx=8)

        tk.Button(
            top, text="Reset Navettes", command=self._reset_navettes,
            bg="#2c3e50", fg="white", relief=tk.FLAT, padx=10, pady=3
        ).pack(side=tk.RIGHT)

        main = tk.Frame(self.root, bg="#ffffff")
        main.pack(fill=tk.BOTH, expand=True)

        self.canvas = tk.Canvas(main, width=900, height=800, bg="#ffffff", highlightthickness=0)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        panel = tk.Frame(main, width=560, bg="#f8f9fa", padx=10, pady=6, relief=tk.GROOVE, bd=1)
        panel.pack(side=tk.RIGHT, fill=tk.Y)
        panel.pack_propagate(False)

        # --- 1. DESTINATION NAVETTE ---
        tk.Label(
            panel, text="1. SELECTION & VALIDATION DESTINATION", bg="#f8f9fa", fg="#1f618d",
            font=("Segoe UI", 9, "bold")
        ).pack(anchor="w")

        row_sel = tk.Frame(panel, bg="#f8f9fa")
        row_sel.pack(fill=tk.X, pady=(2, 3))
        self.combo_nav = ttk.Combobox(
            row_sel, textvariable=self.nav_selectionnee,
            values=["NAV_1", "NAV_2", "NAV_3"], state="readonly", width=10, font=("Segoe UI", 9)
        )
        self.combo_nav.pack(side=tk.LEFT, padx=(0, 6))
        self.combo_troncon = ttk.Combobox(
            row_sel, textvariable=self.troncon_selectionne,
            values=TRONCONS, state="readonly", width=16, font=("Segoe UI", 9)
        )
        self.combo_troncon.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.combo_troncon.bind(
            "<<ComboboxSelected>>",
            lambda e: self._preparer_destination(self.troncon_selectionne.get())
        )

        grid_rob = tk.Frame(panel, bg="#f8f9fa")
        grid_rob.pack(fill=tk.X, pady=(0, 4))
        for idx, (nom_rob, tr_rob, _, _) in enumerate(ROBOTS_SCHEMA):
            btn = tk.Button(
                grid_rob, text=f"Selectionner {nom_rob} ({tr_rob})",
                command=lambda t=tr_rob: self._preparer_destination(t),
                bg="#34495e", fg="white", font=("Segoe UI", 8, "bold"), relief=tk.FLAT, pady=2
            )
            btn.grid(row=idx // 2, column=idx % 2, padx=2, pady=1, sticky="ew")
        grid_rob.columnconfigure(0, weight=1)
        grid_rob.columnconfigure(1, weight=1)

        row_btns = tk.Frame(panel, bg="#f8f9fa")
        row_btns.pack(fill=tk.X, pady=(0, 6))
        self.btn_valider = tk.Button(
            row_btns, text="VALIDER DESTINATION", command=self._valider_destination,
            bg="#27ae60", fg="white", font=("Segoe UI", 8, "bold"), relief=tk.FLAT, pady=5
        )
        self.btn_valider.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 2))

        tk.Button(
            row_btns, text="LIBERER (CENTRE)", command=self._liberer_selection,
            bg="#2980b9", fg="white", font=("Segoe UI", 8, "bold"), relief=tk.FLAT, pady=5
        ).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)

        tk.Button(
            row_btns, text="RETIRER NAVETTE", command=self._retirer_selection,
            bg="#c0392b", fg="white", font=("Segoe UI", 8, "bold"), relief=tk.FLAT, pady=5
        ).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(2, 0))

        # --- 2. TEST AIGUILLAGES ---
        hdr_aig = tk.Frame(panel, bg="#f8f9fa")
        hdr_aig.pack(fill=tk.X, pady=(2, 2))
        tk.Label(
            hdr_aig, text="2. TEST AIGUILLAGES :",
            bg="#f8f9fa", fg="#1e8449", font=("Segoe UI", 9, "bold")
        ).pack(side=tk.LEFT)

        self.btn_test_aig = tk.Button(
            hdr_aig, text="TEST AIGUILLAGES : OFF", command=self._basculer_test_aiguillages,
            bg="#7f8c8d", fg="white", font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=8, pady=2
        )
        self.btn_test_aig.pack(side=tk.RIGHT, padx=(4, 0))

        tk.Button(
            hdr_aig, text="Tout G (Defaut)", command=self._tout_aig_gauche,
            bg="#2e86c1", fg="white", font=("Segoe UI", 7, "bold"), relief=tk.FLAT, padx=6, pady=2
        ).pack(side=tk.RIGHT)

        grid_aig = tk.Frame(panel, bg="#f8f9fa")
        grid_aig.pack(fill=tk.X, pady=(0, 6))
        for idx, aig_nom in enumerate(("A1", "A2", "A11", "A12")):
            cell = tk.Frame(grid_aig, bg="#ffffff", bd=1, relief=tk.SOLID, padx=4, pady=2)
            cell.grid(row=idx // 2, column=idx % 2, padx=2, pady=2, sticky="ew")
            tk.Label(
                cell, text=f"{aig_nom} :",
                bg="#ffffff", fg="#145a32", font=("Segoe UI", 8, "bold")
            ).pack(side=tk.LEFT)

            lbl_ret = tk.Label(
                cell, text="G/?", bg="#ffffff", fg="#7f8c8d", font=("Consolas", 7, "bold"), width=6
            )
            lbl_ret.pack(side=tk.LEFT, padx=2)
            self.lbls_aig_retour[aig_nom] = lbl_ret

            var_pos = tk.StringVar(value="G")
            self.vars_aig_ui[aig_nom] = var_pos
            cb = ttk.Combobox(
                cell, textvariable=var_pos, values=["G", "D"],
                state="readonly", width=4, font=("Segoe UI", 8, "bold")
            )
            cb.pack(side=tk.RIGHT)
            cb.bind("<<ComboboxSelected>>", lambda e, a=aig_nom, v=var_pos: self._changer_test_aig(a, v.get()))
        grid_aig.columnconfigure(0, weight=1)
        grid_aig.columnconfigure(1, weight=1)

        # --- 3. CONTROLE VERROUS ROBOTS PIi ---
        hdr_pi = tk.Frame(panel, bg="#f8f9fa")
        hdr_pi.pack(fill=tk.X, pady=(2, 2))
        tk.Label(
            hdr_pi, text="3. CONSIGNES PIi / PRESENCES CPIi :",
            bg="#f8f9fa", fg="#8e44ad", font=("Segoe UI", 9, "bold")
        ).pack(side=tk.LEFT)
        tk.Button(
            hdr_pi, text="Tout AUTO", command=self._tout_auto_pi,
            bg="#7f8c8d", fg="white", font=("Segoe UI", 7, "bold"), relief=tk.FLAT, padx=6
        ).pack(side=tk.RIGHT)

        grid_pi = tk.Frame(panel, bg="#f8f9fa")
        grid_pi.pack(fill=tk.X, pady=(0, 6))
        for idx, (nom_pi, nom_cpi, tr_rob, _, _) in enumerate(INDEXEURS_POSE):
            cell = tk.Frame(grid_pi, bg="#ffffff", bd=1, relief=tk.SOLID, padx=4, pady=2)
            cell.grid(row=idx // 2, column=idx % 2, padx=2, pady=1, sticky="ew")
            tk.Label(
                cell, text=f"{nom_pi} ({nom_cpi}/{tr_rob})",
                bg="#ffffff", fg="#4a235a", font=("Segoe UI", 7, "bold")
            ).pack(side=tk.LEFT)
            var_mode = tk.StringVar(value="AUTO")
            self.vars_pi_ui[nom_pi] = var_mode
            cb = ttk.Combobox(
                cell, textvariable=var_mode, values=["AUTO", "ACTIF", "DESACTIF"],
                state="readonly", width=9, font=("Segoe UI", 7, "bold")
            )
            cb.pack(side=tk.RIGHT)
            cb.bind("<<ComboboxSelected>>", lambda e, n=nom_pi, v=var_mode: self._changer_mode_pi(n, v.get()))
        grid_pi.columnconfigure(0, weight=1)
        grid_pi.columnconfigure(1, weight=1)

        # --- 4. CONTROLE STOPS STi ---
        hdr_st = tk.Frame(panel, bg="#f8f9fa")
        hdr_st.pack(fill=tk.X, pady=(2, 2))
        tk.Label(
            hdr_st, text="4. STOPS STi - AUTO / ACTIF / DESACTIF :",
            bg="#f8f9fa", fg="#2471a3", font=("Segoe UI", 9, "bold")
        ).pack(side=tk.LEFT)
        tk.Button(
            hdr_st, text="Tout AUTO", command=self._tout_auto_stops,
            bg="#7f8c8d", fg="white", font=("Segoe UI", 7, "bold"), relief=tk.FLAT, padx=6
        ).pack(side=tk.RIGHT)

        grid_st = tk.Frame(panel, bg="#f8f9fa")
        grid_st.pack(fill=tk.X, pady=(0, 6))
        for idx, (nom_st, tr_st, _, _) in enumerate(STOPS_POSE):
            cell = tk.Frame(grid_st, bg="#ffffff", bd=1, relief=tk.SOLID, padx=4, pady=1)
            cell.grid(row=idx // 2, column=idx % 2, padx=2, pady=1, sticky="ew")
            tk.Label(
                cell, text=f"{nom_st} ({tr_st})",
                bg="#ffffff", fg="#1b4f72", font=("Segoe UI", 7, "bold")
            ).pack(side=tk.LEFT)
            var_mode = tk.StringVar(value="AUTO")
            self.vars_stops_ui[nom_st] = var_mode
            cb = ttk.Combobox(
                cell, textvariable=var_mode, values=["AUTO", "ACTIF", "DESACTIF"],
                state="readonly", width=9, font=("Segoe UI", 7, "bold")
            )
            cb.pack(side=tk.RIGHT)
            cb.bind("<<ComboboxSelected>>", lambda e, n=nom_st, v=var_mode: self._changer_mode_stop(n, v.get()))
        grid_st.columnconfigure(0, weight=1)
        grid_st.columnconfigure(1, weight=1)

        # --- 5. DIAGNOSTIC ---
        tk.Label(
            panel, text="5. DIAGNOSTIC TEMPS REEL :",
            bg="#f8f9fa", font=("Segoe UI", 9, "bold")
        ).pack(anchor="w")
        self.lbl_etat_nav = tk.Label(
            panel, text="En attente detection capteurs...",
            bg="#ffffff", fg="#2c3e50", font=("Consolas", 8),
            justify=tk.LEFT, anchor="nw", padx=6, pady=4, relief=tk.SOLID, bd=1
        )
        self.lbl_etat_nav.pack(fill=tk.BOTH, expand=True)

    def _basculer_test_aiguillages(self):
        self.ctrl.mode_test_aig = not self.ctrl.mode_test_aig
        if self.ctrl.mode_test_aig:
            self.btn_test_aig.config(text="TEST AIGUILLAGES : ON", bg="#e67e22")
            self.lbl_info.config(
                text="MODE TEST : consignes STi=0 (aucune preuve mécanique)",
                fg="#d35400"
            )
        else:
            self.btn_test_aig.config(text="TEST AIGUILLAGES : OFF", bg="#7f8c8d")
            self.lbl_info.config(
                text="Retour mode normal : corridor STi continu + ST1 libre",
                fg="#2c3e50"
            )

    def _changer_test_aig(self, aig_nom: str, pos: str):
        self.ctrl.test_aig_positions[aig_nom] = pos
        if not self.ctrl.mode_test_aig:
            self.ctrl.mode_test_aig = True
            self.btn_test_aig.config(text="TEST AIGUILLAGES : ON", bg="#e67e22")
        self.lbl_info.config(text=f"TEST AIGUILLAGE {aig_nom} -> {pos} (Stops STi=0)", fg="#d35400")

    def _tout_aig_gauche(self):
        for k in self.ctrl.test_aig_positions:
            self.ctrl.test_aig_positions[k] = "G"
        for var in self.vars_aig_ui.values():
            var.set("G")
        self.lbl_info.config(text="Consigne test aiguillages : Tous a Gauche (G)", fg="#1e8449")

    def _changer_mode_stop(self, nom_st: str, mode: str):
        self.ctrl.mode_stops[nom_st] = mode
        self.lbl_info.config(text=f"STOP {nom_st} passe en mode {mode}")

    def _changer_mode_pi(self, nom_pi: str, mode: str):
        self.ctrl.mode_indexeurs[nom_pi] = mode
        self.lbl_info.config(text=f"CONSIGNE {nom_pi} passe en mode {mode}")

    def _tout_auto_stops(self):
        for k in self.ctrl.mode_stops:
            self.ctrl.mode_stops[k] = "AUTO"
        for var in self.vars_stops_ui.values():
            var.set("AUTO")
        self.lbl_info.config(text="Tous les stops STi remis en mode AUTO")

    def _tout_auto_pi(self):
        for k in self.ctrl.mode_indexeurs:
            self.ctrl.mode_indexeurs[k] = "AUTO"
        for var in self.vars_pi_ui.values():
            var.set("AUTO")
        self.lbl_info.config(text="Tous les verrous robots PIi remis en mode AUTO")

    def _dessiner_pose_complete(self):
        c = self.canvas
        c.create_text(
            290, 10, text="Synoptique Montrac MFJA - Capteurs (PS/CP/CPI) & Actionneurs (STi/PIi/Ai)",
            fill="#000000", font=("Segoe UI", 10, "bold")
        )

        # Rails du circuit
        c.create_line(112, 250, 112, 110, fill="#222222", width=2)
        c.create_arc(112, 70, 192, 150, start=90, extent=90, style=tk.ARC, outline="#222222", width=2)
        c.create_line(152, 70, 335, 70, fill="#222222", width=2)
        c.create_arc(295, 70, 375, 150, start=0, extent=90, style=tk.ARC, outline="#222222", width=2)
        c.create_line(375, 110, 375, 250, fill="#222222", width=2)

        c.create_line(112, 250, 112, 515, fill="#222222", width=2)
        c.create_line(112, 250, 540, 250, fill="#222222", width=2)
        c.create_line(112, 515, 540, 515, fill="#222222", width=2)
        c.create_line(435, 250, 435, 515, fill="#222222", width=2)
        c.create_line(435, 290, 435, 475, fill="#222222", width=2)
        c.create_arc(395, 250, 435, 290, start=0, extent=90, style=tk.ARC, outline="#222222", width=2)
        c.create_arc(395, 475, 435, 515, start=270, extent=90, style=tk.ARC, outline="#222222", width=2)

        c.create_line(475, 250, 545, 250, fill="#555555", width=1.5, dash=(2, 3))
        c.create_line(475, 515, 545, 515, fill="#555555", width=1.5, dash=(2, 3))

        c.create_line(112, 515, 112, 640, fill="#222222", width=2)
        c.create_arc(112, 600, 192, 680, start=180, extent=90, style=tk.ARC, outline="#222222", width=2)
        c.create_line(152, 680, 335, 680, fill="#222222", width=2)
        c.create_arc(295, 600, 375, 680, start=270, extent=90, style=tk.ARC, outline="#222222", width=2)
        c.create_line(375, 640, 375, 515, fill="#222222", width=2)

        c.create_arc(112, 250, 165, 305, start=90, extent=90, style=tk.ARC, outline="#222222", width=2)
        c.create_arc(112, 460, 165, 515, start=180, extent=90, style=tk.ARC, outline="#222222", width=2)
        c.create_arc(325, 250, 375, 305, start=0, extent=90, style=tk.ARC, outline="#222222", width=2)
        c.create_arc(325, 460, 375, 515, start=270, extent=90, style=tk.ARC, outline="#222222", width=2)

        for x1, y1, x2, y2, _ in ZONES_INDEXAGE:
            c.create_rectangle(x1, y1, x2, y2, fill="#2980b9", outline="#1f618d", width=1)

        for nom_rob, tr_rob, rx, ry in ROBOTS_SCHEMA:
            rbox = c.create_rectangle(
                rx - 44, ry - 12, rx + 44, ry + 12,
                fill="#ebedef", outline="#5d6d7e", width=1.5
            )
            rtxt = c.create_text(rx, ry, text=nom_rob, fill="#1b2631", font=("Segoe UI", 8, "bold"))
            self.robot_boxes[tr_rob] = (rbox, rtxt)
            for item in (rbox, rtxt):
                c.tag_bind(item, "<Button-1>", lambda e, t=tr_rob: self._preparer_destination(t))

        r = 34
        for nom, x, y, _, _, ld, lg, lv, ldi in AIGUILLAGES_POSE:
            oval = c.create_oval(x - r, y - r, x + r, y + r, fill="#d5dfd3", outline="#c2d1be", width=1.5)
            self.aig_ovals[nom] = oval
            c.create_text(x - 16, y + 4, text=nom, fill="#3c6e3c", font=("Segoe UI", 10, "bold"))
            ptxt = c.create_text(x + 12, y - 10, text=f"{lg}/{ld}", fill="#7f8c8d", font=("Segoe UI", 7, "bold"))
            self.aig_pos_texts[nom] = ptxt
            c.create_text(x - 24, y - 22, text=ldi, fill="#27ae60", font=("Segoe UI", 7, "bold"))
            c.create_text(x - 22, y + 22, text=lv, fill="#c0392b", font=("Segoe UI", 7, "bold"))

        for tr, (tx, ty) in POS_ZONE_TRONCON.items():
            zrect = c.create_rectangle(
                tx - 34, ty - 10, tx + 34, ty + 10,
                fill="#f8f9f9", outline="#aeb6bf", width=1.1, dash=(3, 2)
            )
            ztxt = c.create_text(tx, ty, text=tr, fill="#566573", font=("Segoe UI", 7, "bold"))
            self.troncon_zones[tr] = (zrect, ztxt)
            for item in (zrect, ztxt):
                c.tag_bind(item, "<Button-1>", lambda e, t=tr: self._preparer_destination(t))

        for nom_st, _, sx, sy in STOPS_POSE:
            sdot = c.create_rectangle(sx - 5, sy - 5, sx + 5, sy + 5, fill="#c0392b", outline="#7b241c")
            c.create_text(sx + 18, sy, text=nom_st, fill="#2471a3", font=("Segoe UI", 7, "bold"))
            self.stop_dots[nom_st] = sdot

        for nom, sx, sy in STOPS_REPERES:
            c.create_rectangle(sx - 4, sy - 4, sx + 4, sy + 4, fill="#2471a3", outline="")
            c.create_text(sx + 16, sy, text=nom, fill="#2471a3", font=("Segoe UI", 7, "bold"))

        for nom_pi, _, _, px, py in INDEXEURS_POSE:
            pdot = c.create_rectangle(px - 5, py - 5, px + 5, py + 5, fill="#8e44ad", outline="#333333", width=1.2)
            c.create_text(px + 15, py, text=nom_pi, fill="#8e44ad", font=("Segoe UI", 7, "bold"))
            self.pi_dots[nom_pi] = pdot

        for nom_cap, _, x, y, _ in CAPTEURS_POSE:
            dot = c.create_oval(x - 5, y - 5, x + 5, y + 5, fill="#c0392b", outline="#7b241c", width=1)
            txt = c.create_text(
                x, y + 13 if y > 400 else y + 12,
                text=nom_cap, fill="#c0392b", font=("Segoe UI", 7, "bold")
            )
            self.capteur_dots[nom_cap] = dot
            self.capteur_texts[nom_cap] = txt

        for nom, x, y, ctype in CAPTEURS_REPERES:
            col = COULEUR_CAPTEUR_TYPE[ctype]
            c.create_oval(x - 4, y - 4, x + 4, y + 4, fill=col, outline="#333333", width=1)
            c.create_text(x, y + 12, text=nom, fill=col, font=("Segoe UI", 7, "bold"))

    def _reset_navettes(self):
        self.ctrl.reset_navettes()
        self.lbl_info.config(text="Suivi reinitialise : en attente detection capteur", fg="#2c3e50")

    def _preparer_destination(self, troncon: str):
        if troncon not in TRONCONS:
            return
        self.troncon_selectionne.set(troncon)
        nav_id = self.nav_selectionnee.get()
        self.btn_valider.config(bg="#e67e22", text=f"VALIDER -> {troncon}")
        self.lbl_info.config(
            text=f"CIBLE PREPAREE : {nav_id} -> {troncon} (appuyez sur VALIDER)",
            fg="#d35400"
        )

    def _valider_destination(self):
        nav_id = self.nav_selectionnee.get()
        cible = self.troncon_selectionne.get()
        ok, msg = self.ctrl.valider_destination(nav_id, cible)
        if ok:
            self.btn_test_aig.config(text="TEST AIGUILLAGES : OFF", bg="#7f8c8d")
            self.btn_valider.config(bg="#27ae60", text="VALIDER DESTINATION")
            self.lbl_info.config(text=msg, fg="#1e8449")
        else:
            self.lbl_info.config(text=f"ERR : {msg}", fg="#c0392b")

    def _liberer_selection(self):
        nav_id = self.nav_selectionnee.get()
        ok, msg = self.ctrl.liberer_navette(nav_id)
        if ok:
            self.btn_valider.config(bg="#27ae60", text="VALIDER DESTINATION")
            self.lbl_info.config(text=msg, fg="#1f618d")
        else:
            self.lbl_info.config(text=f"ERR : {msg}", fg="#c0392b")

    def _retirer_selection(self):
        nav_id = self.nav_selectionnee.get()
        ok, msg = self.ctrl.retirer_navette(nav_id)
        if ok:
            self.btn_valider.config(bg="#27ae60", text="VALIDER DESTINATION")
            self.lbl_info.config(text=msg, fg="#c0392b")
        else:
            self.lbl_info.config(text=f"ERR : {msg}", fg="#c0392b")

    def _rafraichir_ui(self):
        if not self.running:
            return
        try:
            snap = self.ctrl.get_snapshot_etat()
            namespace = snap["namespace"]
            self.pilotage_actif_var.set(snap["pilotage_actif"])
            if snap["connected"]:
                self.lbl_status.config(text=f"ROS PRET ({namespace}) | SIMULE={snap['simulated']}", bg="#27ae60")
            else:
                self.lbl_status.config(text=f"ROS INDISPONIBLE ({namespace})", bg="#c0392b")

            previous_error = getattr(self, "_displayed_error", "")
            if snap["error"]:
                self.lbl_info.config(text=snap["error"], fg="#c0392b")
            elif previous_error and self.lbl_info.cget("text") == previous_error:
                self.lbl_info.config(text="", fg="#1f618d")
            self._displayed_error = snap["error"]
            capteurs = snap["capteurs"]
            actionneurs = snap["actionneurs"]
            nav_copie: Dict[str, Navette] = snap["navettes"]

            for nom_cap, dot in self.capteur_dots.items():
                actif = capteurs.get(nom_cap, 0) == 1
                col = "#999999" if nom_cap not in capteurs else ("#27ae60" if actif else "#c0392b")
                self.canvas.itemconfig(dot, fill=col, outline="#145a32" if actif else "#7b241c")
                self.canvas.itemconfig(self.capteur_texts[nom_cap], fill=col)

            for nom_st, sdot in self.stop_dots.items():
                ouvert = actionneurs.get(nom_st, 0) == 1
                self.canvas.itemconfig(sdot, fill="#999999" if nom_st not in actionneurs else ("#27ae60" if ouvert else "#c0392b"))

            for nom_pi, pdot in self.pi_dots.items():
                verrouille = actionneurs.get(nom_pi, 0) == 1
                self.canvas.itemconfig(pdot, fill="#999999" if nom_pi not in actionneurs else ("#27ae60" if verrouille else "#8e44ad"))

            for nom, _, _, cap_d, cap_g, ld, lg, _, _ in AIGUILLAGES_POSE:
                is_d = (capteurs.get(cap_d, 0) == 1) if cap_d else False
                is_g = (capteurs.get(cap_g, 0) == 1) if cap_g else False
                actif = is_d or is_g
                self.canvas.itemconfig(
                    self.aig_ovals[nom],
                    fill="#a9dfbf" if actif else "#d5dfd3",
                    outline="#27ae60" if actif else "#c2d1be",
                )
                etat_txt = f"{lg}=1" if is_g else (f"{ld}=1" if is_d else f"{lg}/{ld}")
                self.canvas.itemconfig(self.aig_pos_texts[nom], fill="#145a32" if actif else "#7f8c8d", text=etat_txt)

                if nom in self.lbls_aig_retour:
                    ret_str = "G=1" if is_g else ("D=1" if is_d else ("INCONNU" if cap_d not in capteurs or cap_g not in capteurs else "TRANS"))
                    self.lbls_aig_retour[nom].config(
                        text=ret_str,
                        fg="#1e8449" if actif else "#d35400"
                    )

            cible_ui = self.troncon_selectionne.get()
            for tr, (zrect, _) in self.troncon_zones.items():
                self.canvas.itemconfig(
                    zrect,
                    outline="#e67e22" if tr == cible_ui else "#aeb6bf",
                    width=2.2 if tr == cible_ui else 1.1,
                )

            for tr_rob, (rbox, rtxt) in self.robot_boxes.items():
                nav_au_poste = any(n.troncon == tr_rob and n.en_attente_livraison for n in nav_copie.values())
                self.canvas.itemconfig(
                    rbox,
                    fill="#999999" if not snap["connected"] else ("#27ae60" if nav_au_poste else "#ebedef"),
                    outline="#145a32" if snap["connected"] and nav_au_poste else "#5d6d7e",
                )
                self.canvas.itemconfig(rtxt, fill="#ffffff" if nav_au_poste else "#1b2631")

            for items in self.navette_items.values():
                for item_id in items:
                    self.canvas.delete(item_id)
            self.navette_items.clear()

            for nav_id, nav in nav_copie.items():
                x, y = POS_NAVETTE_RAIL.get(nav.troncon, (240, 250))
                est_sel = (nav_id == self.nav_selectionnee.get())
                halo = self.canvas.create_oval(
                    x - 42, y - 18, x + 42, y + 18,
                    fill="", outline="#f39c12" if est_sel else "#2980b9",
                    width=2.5 if est_sel else 1.5, dash=(3, 2)
                )
                rect = self.canvas.create_rectangle(
                    x - 36, y - 12, x + 36, y + 12,
                    fill="#999999" if not snap["connected"] else ("#d35400" if nav.en_attente_livraison else "#1f618d"),
                    outline="#f1c40f" if est_sel else "#ffffff", width=2.5 if est_sel else 1.5
                )
                label = f"{nav_id} ({nav.capteur})" if nav.capteur else nav_id
                txt = self.canvas.create_text(x, y, text=label, fill="#ffffff", font=("Segoe UI", 8, "bold"))
                for item in (halo, rect, txt):
                    self.canvas.tag_bind(item, "<Button-1>", lambda e, nid=nav_id: self.nav_selectionnee.set(nid))
                self.navette_items[nav_id] = [halo, rect, txt]

            if snap["mode_test_aig"]:
                a1 = "D" if capteurs.get("D1D") else ("G" if capteurs.get("D1G") else "?")
                a2 = "D" if capteurs.get("D2D") else ("G" if capteurs.get("D2G") else "?")
                a11 = "D" if capteurs.get("D11D") else ("G" if capteurs.get("D11G") else "?")
                a12 = "D" if capteurs.get("D12D") else ("G" if capteurs.get("D12G") else "?")
                self.lbl_etat_nav.config(
                    text=(
                        f"[MODE TEST AIGUILLAGES ACTIF - STOPS=0]\n"
                        f"A1={a1} | A2={a2} | A11={a11} | A12={a12}"
                    )
                )
            elif nav_copie:
                lignes = []
                for nid, nav in nav_copie.items():
                    statut = "POSTE (suivi)" if nav.en_attente_livraison else (f"-> {nav.cible}" if nav.cible else "ROND CENTRE")
                    lignes.append(f"{nid} : {nav.troncon} ({nav.capteur}) [{statut}]")
                    lignes.append(f"  {nav.decision_txt}")
                self.lbl_etat_nav.config(text="\n".join(lignes))
            else:
                self.lbl_etat_nav.config(text="Aucune navette detectee")

            self.root.after(120, self._rafraichir_ui)
        except tk.TclError:
            self.running = False

    def fermer(self):
        self.running = False
        self._closing_error = None
        def shutdown():
            try:
                self.ctrl.arreter()
                self.ctrl.plc.disconnect()
            except Exception as exc:
                self._closing_error = str(exc)
        worker = threading.Thread(target=shutdown, name='ihm-shutdown', daemon=False)
        worker.start()
        def finish():
            if worker.is_alive():
                self.root.after(50, finish)
            elif self._closing_error:
                self.lbl_status.config(text=self._closing_error, bg="#c0392b")
            else:
                self.root.destroy()
        finish()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="IHM Montrac via ROS 2 exclusivement")
    parser.add_argument('--namespace', default='/conveyor')
    parser.add_argument('--uncertainty-path', required=True)
    args = parser.parse_args()
    plc = AutomateConvoyeur(namespace=args.namespace, uncertainty_path=args.uncertainty_path)
    try:
        plc.connect()
        supervision = SupervisionMontrac(plc)
        supervision.demarrer()
        root = tk.Tk()
        app = SynoptiqueMontracIHM(root, supervision)
        root.protocol("WM_DELETE_WINDOW", app.fermer)
        root.mainloop()
    finally:
        if 'supervision' in globals():
            supervision.arreter()
        plc.disconnect()
