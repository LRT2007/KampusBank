"""Graphiques de l'interface : courbe du solde, barres par mois et répartition."""

import tkinter as tk
from dataclasses import dataclass
from decimal import Decimal
from tkinter import font as tkfont
from tkinter import ttk

from kampusbank.domaine.montants import euros, graduations
from kampusbank.ihm.vues.dessin import rectangle
from kampusbank.ihm.vues.style import (
    BLANC,
    BLEU,
    BLEU_PALE,
    BORDURE,
    CORPS,
    ENCRE,
    GRIS,
    GRIS_PALE,
    ORANGE,
    PETIT,
    px,
)


@dataclass(frozen=True)
class PointSolde:
    """Solde total après une opération, ou à la fin d'un jour."""

    date: str
    libelle: str
    solde: Decimal


@dataclass(frozen=True)
class BarresMois:
    """Dépôts et retraits d'un mois."""

    nom: str
    depots: Decimal
    retraits: Decimal


@dataclass(frozen=True)
class Part:
    """Ligne d'une répartition ; `detail` s'ajoute à la valeur affichée."""

    libelle: str
    grandeur: Decimal
    valeur: str
    detail: str
    couleur: str


class Graphique(tk.Canvas):
    """Base commune : axe des montants, et détail de l'étape survolée par la souris."""

    def __init__(self, parent: tk.Misc, vide: str) -> None:
        super().__init__(parent, width=1, height=1, background=BLANC, highlightthickness=0)
        self._vide = vide
        self._gauche = self._bas = self._unite = self._pas = 0.0
        self._police = tkfont.Font(self, font=PETIT)
        self.bind("<Configure>", lambda _e: self._dessiner())
        self.bind("<Motion>", lambda e: self._survoler(e.x))
        self.bind("<Leave>", lambda _e: self.delete("detail"))

    def _etapes(self) -> int:
        """Nombre de divisions de l'axe horizontal."""
        raise NotImplementedError

    def _maximum(self) -> Decimal:
        """Plus grand montant à représenter."""
        raise NotImplementedError

    def _tracer(self, largeur: int, hauteur: int) -> None:
        """Dessine les données, une fois les axes en place."""
        raise NotImplementedError

    def _detailler(self, rang: int) -> None:
        """Montre le détail d'une étape."""
        raise NotImplementedError

    def _dessiner(self) -> None:
        self.delete("all")
        largeur, hauteur = self.winfo_width(), self.winfo_height()
        if largeur <= 1:
            return
        if not self._etapes():
            self.create_text(
                largeur // 2, hauteur // 2, fill=GRIS, font=CORPS, width=largeur,
                text=self._vide, justify="center",
            )
            return
        valeurs = graduations(self._maximum())
        legendes = [f"{euros(Decimal(v))[:-5]} €" for v in valeurs]
        self._gauche = max(self._police.measure(t) for t in legendes) + px(self, 10)
        self._bas, haut = hauteur - px(self, 24), px(self, 10)
        self._unite = (self._bas - haut) / valeurs[-1]
        self._pas = (largeur - self._gauche) / self._etapes()
        # Quand la place manque, une graduation sur deux garde son texte.
        serre = (self._bas - haut) / len(valeurs) < self._police.metrics("linespace")
        for rang, (valeur, legende) in enumerate(zip(valeurs, legendes, strict=True)):
            y = self._y(Decimal(valeur))
            self.create_line(self._gauche, y, largeur, y, fill=BORDURE)
            if not serre or rang % 2 == 0:
                self.create_text(
                    self._gauche - px(self, 8), y, text=legende, fill=GRIS, font=PETIT,
                    anchor="e",
                )
        self._tracer(largeur, hauteur)

    def _y(self, montant: Decimal) -> float:
        return self._bas - float(montant) * self._unite

    def _centre(self, rang: int) -> float:
        return self._gauche + (rang + 0.5) * self._pas

    def _survoler(self, x: int) -> None:
        self.delete("detail")
        if self._etapes() and x >= self._gauche:
            self._detailler(min(int((x - self._gauche) / self._pas), self._etapes() - 1))

    def _bulle(self, centre: float, y: float, texte: str) -> None:
        """Affiche un texte au-dessus d'un point, ou en dessous s'il n'y a pas la place."""
        marge, distance = px(self, 10), px(self, 10)
        lignes = texte.split("\n")
        place = max(self._police.measure(t) for t in lignes) + 2 * marge
        haut = len(lignes) * self._police.metrics("linespace") + marge
        gauche = min(max(centre - place / 2, 0), self.winfo_width() - place)
        sommet = y - haut - distance
        if sommet < 0:
            sommet = max(0, min(y + distance, self._bas - haut))
        fond = rectangle(self, place, haut, px(self, 8), ENCRE)
        self.create_image(gauche, sommet, image=fond, anchor="nw", tags="detail")
        self.create_text(
            gauche + marge, sommet + haut / 2, text=texte, fill=BLANC, font=PETIT, anchor="w",
            tags="detail",
        )


class CourbeSolde(Graphique):
    """Évolution d'un solde : un palier par étape."""

    def __init__(self, parent: tk.Misc, vide: str) -> None:
        self._points: list[PointSolde] = []
        super().__init__(parent, vide)

    def definir(self, points: list[PointSolde]) -> None:
        """Remplace les points."""
        self._points = points
        self._dessiner()

    def _etapes(self) -> int:
        return len(self._points)

    def _maximum(self) -> Decimal:
        return max(p.solde for p in self._points)

    def _tracer(self, largeur: int, hauteur: int) -> None:
        trace: list[float] = []
        for rang, point in enumerate(self._points):
            x, y = self._gauche + rang * self._pas, self._y(point.solde)
            trace += [x, y, x + self._pas, y]
        self.create_polygon(
            self._gauche, self._bas, *trace, largeur, self._bas, fill=BLEU_PALE, outline=""
        )
        self.create_line(*trace, fill=BLEU, width=px(self, 2), capstyle="round")
        bas = hauteur - px(self, 8)
        self.create_text(
            self._gauche, bas, text=self._points[0].date, fill=GRIS, font=PETIT, anchor="w"
        )
        if len(self._points) > 1:
            self.create_text(
                largeur, bas, text=self._points[-1].date, fill=GRIS, font=PETIT, anchor="e"
            )

    def _detailler(self, rang: int) -> None:
        point, centre = self._points[rang], self._centre(rang)
        y = self._y(point.solde)
        self.create_line(centre, y, centre, self._bas, fill=BLEU, dash=(3, 3), tags="detail")
        rayon = px(self, 5)
        rond = rectangle(
            self, 2 * rayon + 1, 2 * rayon + 1, rayon, BLANC, ((px(self, 2), BLEU),)
        )
        self.create_image(centre, y, image=rond, tags="detail")
        self._bulle(centre, y, f"{point.date} · {point.libelle}\n{euros(point.solde)}")


class BarresMensuelles(Graphique):
    """Deux barres par mois : dépôts et retraits."""

    LEGENDE = {"Dépôts": BLEU, "Retraits": ORANGE}

    def __init__(self, parent: tk.Misc, vide: str) -> None:
        self._mois: list[BarresMois] = []
        super().__init__(parent, vide)

    def definir(self, mois: list[BarresMois]) -> None:
        """Remplace les mois."""
        self._mois = mois
        self._dessiner()

    def _etapes(self) -> int:
        return len(self._mois)

    def _maximum(self) -> Decimal:
        return max(max(m.depots, m.retraits) for m in self._mois)

    def _tracer(self, largeur: int, hauteur: int) -> None:
        barre = min(px(self, 24), int(self._pas / 3))
        for rang, mois in enumerate(self._mois):
            centre = round(self._centre(rang))
            for x, montant, couleur in (
                (centre - barre - 1, mois.depots, BLEU), (centre + 1, mois.retraits, ORANGE),
            ):
                self._barre(x, barre, round(float(montant) * self._unite), couleur)
            self.create_text(
                centre, hauteur - px(self, 8), text=mois.nom, fill=GRIS, font=PETIT
            )

    def _barre(self, x: int, largeur: int, hauteur: int, couleur: str) -> None:
        """Barre au sommet arrondi, posée sur l'axe."""
        if hauteur <= 0:
            return
        rayon = px(self, 4)
        bas = round(self._bas)
        if hauteur > 2 * rayon:
            sommet = rectangle(self, largeur, 2 * rayon, rayon, couleur)
            self.create_image(x, bas - hauteur, image=sommet, anchor="nw")
            hauteur -= rayon
        self.create_rectangle(
            x, bas - hauteur, x + largeur, bas, fill=couleur, outline=""
        )

    def _detailler(self, rang: int) -> None:
        mois = self._mois[rang]
        self._bulle(
            self._centre(rang), self._y(max(mois.depots, mois.retraits)),
            f"{mois.nom}\nDépôts : {euros(mois.depots)}\nRetraits : {euros(mois.retraits)}",
        )


class Legende(ttk.Frame):
    """Carré de couleur et nom de chaque série."""

    def __init__(self, parent: tk.Misc, series: dict[str, str]) -> None:
        super().__init__(parent, style="Blanc.TFrame")
        for nom, couleur in series.items():
            ttk.Label(
                self, text=f" {nom}", style="Discret.TLabel", compound="left",
                image=rectangle(self, px(self, 12), px(self, 12), px(self, 3), couleur),
            ).pack(side="left", padx=(px(self, 14), 0))


class Repartition(ttk.Frame):
    """Barres horizontales, de la même échelle."""

    def __init__(self, parent: tk.Misc, vide: str) -> None:
        super().__init__(parent, style="Blanc.TFrame")
        self._vide = vide
        self.columnconfigure(1, weight=1)

    def definir(self, parts: list[Part]) -> None:
        """Remplace les barres."""
        for ancien in self.winfo_children():
            ancien.destroy()
        if not parts:
            ttk.Label(self, text=self._vide, style="Discret.TLabel").grid(row=0, column=0)
        maximum = max((p.grandeur for p in parts), default=Decimal(0)) or Decimal(1)
        for rang, part in enumerate(parts):
            self.rowconfigure(rang, weight=1, uniform="parts")
            ttk.Label(self, text=part.libelle, style="Corps.TLabel").grid(
                row=rang, column=0, sticky="w", padx=(0, px(self, 14))
            )
            fond = tk.Frame(self, background=GRIS_PALE, height=px(self, 12))
            fond.grid(row=rang, column=1, sticky="ew")
            tk.Frame(fond, background=part.couleur).place(
                relwidth=float(part.grandeur / maximum), relheight=1
            )
            ttk.Label(self, text=part.valeur, style="Fort.TLabel").grid(
                row=rang, column=2, sticky="e", padx=(px(self, 14), 0)
            )
            if part.detail:
                ttk.Label(self, text=part.detail, style="Discret.TLabel").grid(
                    row=rang, column=3, sticky="e", padx=(px(self, 14), 0)
                )
