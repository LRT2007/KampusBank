"""Visuels de la banque : carte d'un compte, courbe du solde et répartition des comptes."""

import math
import tkinter as tk
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal
from tkinter import font as tkfont
from tkinter import ttk

from kampusbank.domaine.montants import euros
from kampusbank.ihm.vues.dessin import fond_carte, icone, nuance, rectangle
from kampusbank.ihm.vues.style import (
    BLANC,
    BLEU,
    BLEU_PALE,
    BORDURE,
    CORPS,
    CORPS_FORT,
    ENCRE,
    FOND,
    GRIS,
    GRIS_PALE,
    PETIT,
    PETIT_FORT,
    POLICE_FORTE,
    RAYON_CARTE,
    SARCELLE,
    SOLEIL,
    px,
)

PETITE_CARTE = (208, 132)
GRANDE_CARTE = (260, 160)
CARTE_ACCUEIL = (320, 196)
COULEURS_COMPTES = {"COURANT": ENCRE, "LIVRET_A": BLEU, "PEL": SARCELLE}
COULEUR_INACTIF = "#5d647b"


@dataclass(frozen=True)
class FicheCompte:
    """Ce que l'interface affiche d'un compte."""

    id: int
    code: str
    type: str
    iban: str
    solde: Decimal
    statut: str
    actif: bool
    ouvert_le: str
    titulaire: str = ""

    @property
    def couleur(self) -> str:
        """Couleur du type de compte, grise si le compte est bloqué ou clôturé."""
        return COULEURS_COMPTES.get(self.code, ENCRE) if self.actif else COULEUR_INACTIF

    @property
    def couleur_type(self) -> str:
        """Couleur du type de compte."""
        return COULEURS_COMPTES.get(self.code, ENCRE)


class CarteCompte(tk.Canvas):
    """Compte présenté comme une carte bancaire ; cliquable si une action est donnée."""

    def __init__(
        self,
        parent: tk.Misc,
        taille: tuple[int, int],
        fond: str = BLANC,
        action: Callable[[], None] | None = None,
    ) -> None:
        # Marge autour de la carte : place de l'anneau qui indique le clavier.
        self._marge = px(parent, 3)
        self._largeur, self._hauteur = (px(parent, t) for t in taille)
        super().__init__(
            parent, width=self._largeur + 2 * self._marge, height=self._hauteur + 2 * self._marge,
            background=fond, highlightthickness=0, takefocus=action is not None,
        )
        self._fond = fond
        if action is not None:
            self.configure(cursor="hand2")
            self.bind("<Button-1>", lambda _e: action())
            self.bind("<Return>", lambda _e: action())
            self.bind("<space>", lambda _e: action())
            self.bind("<FocusIn>", lambda _e: self._entourer(True))
            self.bind("<FocusOut>", lambda _e: self._entourer(False))

    def _entourer(self, visible: bool) -> None:
        self.delete("anneau")
        if visible:
            m, rayon = self._marge, px(self, RAYON_CARTE)
            image = rectangle(
                self, self._largeur + 2 * m, self._hauteur + 2 * m, rayon + m, self._fond,
                ((2, BLEU),),
            )
            self.create_image(0, 0, image=image, anchor="nw", tags="anneau")
            self.tag_lower("anneau")

    def definir(self, fiche: FicheCompte | None) -> None:
        """Dessine le compte."""
        self.delete("all")
        if fiche is None:
            return
        m, bord = self._marge, px(self, 16)
        largeur, hauteur = self._largeur, self._hauteur
        image = fond_carte(self, largeur, hauteur, px(self, RAYON_CARTE), fiche.couleur)
        self.create_image(m, m, image=image, anchor="nw")
        self.create_text(
            m + bord, m + bord, text=fiche.type, fill=BLANC, font=CORPS_FORT, anchor="nw"
        )
        if not fiche.actif:
            cadenas = icone(self, "cadenas", px(self, 16), SOLEIL)
            self.create_image(m + largeur - bord, m + bord + 2, image=cadenas, anchor="ne")
        self.create_text(
            m + bord, m + hauteur // 2 + px(self, 6), text=euros(fiche.solde), fill=BLANC,
            font=(POLICE_FORTE, 17), anchor="w",
        )
        self.create_text(
            m + bord, m + hauteur - bord, anchor="sw", font=PETIT,
            text=f"•••• {fiche.iban[-12:]}" if fiche.actif
            else f"{fiche.statut} · •••• {fiche.iban[-3:]}",
            fill=nuance(fiche.couleur, BLANC, 0.8),
        )


class PileCartes(tk.Canvas):
    """Trois cartes empilées, une par type de compte, pour l'écran d'accueil."""

    def __init__(self, parent: tk.Misc, types: dict[str, str]) -> None:
        largeur, hauteur = (px(parent, t) for t in CARTE_ACCUEIL)
        pas, bord = px(parent, 46), px(parent, 18)
        super().__init__(
            parent, width=largeur, height=hauteur + pas * (len(types) - 1), background=ENCRE,
            highlightthickness=0,
        )
        rayon = px(self, RAYON_CARTE)
        for rang, (code, nom) in enumerate(reversed(types.items())):
            # Le bleu nuit de la carte se confondrait avec le fond de l'écran.
            couleur = {"COURANT": "#26336e"}.get(code, COULEURS_COMPTES.get(code, BLEU))
            haut = rang * pas
            image = fond_carte(self, largeur, hauteur, rayon, couleur)
            ombre = rectangle(self, largeur, hauteur, rayon, nuance(ENCRE, couleur, 0.35))
            if rang:
                self.create_image(0, haut - px(self, 2), image=ombre, anchor="nw")
            self.create_image(0, haut, image=image, anchor="nw")
            self.create_text(
                bord, haut + px(self, 14), text=nom, fill=BLANC, font=CORPS_FORT, anchor="nw"
            )
        bas = hauteur + pas * (len(types) - 1)
        puce = rectangle(self, px(self, 38), px(self, 28), px(self, 6), SOLEIL)
        self.create_image(bord, bas - px(self, 92), image=puce, anchor="w")
        self.create_text(
            bord, bas - bord, text="KampusBank", fill="#c3cbea", font=PETIT_FORT, anchor="sw"
        )


@dataclass(frozen=True)
class PointSolde:
    """Solde total après une opération."""

    date: str
    libelle: str
    solde: Decimal


def _graduation(maximum: float) -> int:
    """Écart entre deux graduations : 1, 2 ou 5 fois une puissance de 10."""
    pas = 1
    while True:
        for facteur in (1, 2, 5):
            if pas * facteur * 4 >= maximum:
                return pas * facteur
        pas *= 10


class CourbeSolde(tk.Canvas):
    """Évolution du solde : un palier par opération, le détail au survol."""

    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(
            parent, width=1, height=1, background=BLANC, highlightthickness=0
        )
        self._points: list[PointSolde] = []
        self._police = tkfont.Font(self, font=PETIT)
        self.bind("<Configure>", lambda _e: self._dessiner())
        self.bind("<Motion>", lambda e: self._detailler(e.x))
        self.bind("<Leave>", lambda _e: self.delete("detail"))

    def definir(self, points: list[PointSolde]) -> None:
        """Remplace les points."""
        self._points = points
        self._dessiner()

    def _dessiner(self) -> None:
        self.delete("all")
        largeur, hauteur = self.winfo_width(), self.winfo_height()
        if largeur <= 1:
            return
        if not self._points:
            self.create_text(
                largeur // 2, hauteur // 2, fill=GRIS, font=CORPS, width=largeur,
                text="La courbe apparaîtra après votre première opération.", justify="center",
            )
            return
        maximum = float(max(p.solde for p in self._points))
        pas = _graduation(maximum)
        divisions = max(1, math.ceil(maximum / pas))
        legendes = [f"{euros(Decimal(i * pas))[:-5]} €" for i in range(divisions + 1)]
        self._gauche = max(self._police.measure(t) for t in legendes) + px(self, 10)
        self._bas, haut = hauteur - px(self, 24), px(self, 10)
        self._unite = (self._bas - haut) / (divisions * pas)
        for rang, legende in enumerate(legendes):
            y = self._y(Decimal(rang * pas))
            self.create_line(self._gauche, y, largeur, y, fill=BORDURE)
            self.create_text(
                self._gauche - px(self, 8), y, text=legende, fill=GRIS, font=PETIT, anchor="e"
            )
        self._palier = (largeur - self._gauche) / len(self._points)
        trace: list[float] = []
        for rang, point in enumerate(self._points):
            x, y = self._gauche + rang * self._palier, self._y(point.solde)
            trace += [x, y, x + self._palier, y]
        base = self._y(Decimal(0))
        self.create_polygon(
            self._gauche, base, *trace, largeur, base, fill=BLEU_PALE, outline=""
        )
        self.create_line(*trace, fill=BLEU, width=px(self, 2.4), capstyle="round")
        for x, ancre, point in (
            (self._gauche, "w", self._points[0]), (largeur, "e", self._points[-1]),
        ):
            self.create_text(
                x, hauteur - px(self, 8), text=point.date, fill=GRIS, font=PETIT,
                anchor="w" if ancre == "w" else "e",
            )

    def _y(self, solde: Decimal) -> float:
        return self._bas - float(solde) * self._unite

    def _detailler(self, x: int) -> None:
        self.delete("detail")
        if not self._points or x < self._gauche:
            return
        rang = min(int((x - self._gauche) / self._palier), len(self._points) - 1)
        point = self._points[rang]
        centre = self._gauche + (rang + 0.5) * self._palier
        y = self._y(point.solde)
        self.create_line(centre, y, centre, self._bas, fill=BLEU, dash=(3, 3), tags="detail")
        rayon = px(self, 5)
        point_image = rectangle(
            self, 2 * rayon + 1, 2 * rayon + 1, rayon, BLANC, ((px(self, 2), BLEU),)
        )
        self.create_image(centre, y, image=point_image, tags="detail")
        texte = f"{point.date} · {point.libelle}\n{euros(point.solde)}"
        marge = px(self, 10)
        place = max(self._police.measure(t) for t in texte.split("\n")) + 2 * marge
        haut = 2 * self._police.metrics("linespace") + marge
        gauche = min(max(centre - place / 2, 0), self.winfo_width() - place)
        sommet = y - haut - 2 * rayon
        if sommet < 0:
            sommet = min(y + 2 * rayon, self._bas - haut)
        bulle = rectangle(self, place, haut, px(self, 8), ENCRE)
        self.create_image(gauche, sommet, image=bulle, anchor="nw", tags="detail")
        self.create_text(
            gauche + marge, sommet + haut / 2, text=texte, fill=BLANC, font=PETIT, anchor="w",
            tags="detail",
        )


@dataclass(frozen=True)
class Part:
    """Ligne de la répartition des comptes."""

    libelle: str
    nombre: int
    detail: str
    couleur: str


class Repartition(ttk.Frame):
    """Barres horizontales : le nombre de comptes de chaque type."""

    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent, style="Blanc.TFrame")
        self.columnconfigure(1, weight=1)

    def definir(self, parts: list[Part]) -> None:
        """Remplace les barres."""
        for ancien in self.winfo_children():
            ancien.destroy()
        maximum = max((p.nombre for p in parts), default=0) or 1
        for rang, part in enumerate(parts):
            espace = {"row": rang, "pady": px(self, 9)}
            ttk.Label(self, text=part.libelle, style="Corps.TLabel").grid(
                column=0, sticky="w", padx=(0, px(self, 20)), **espace  # type: ignore[arg-type]
            )
            fond = tk.Frame(self, background=GRIS_PALE, height=px(self, 14))
            fond.grid(column=1, sticky="ew", **espace)  # type: ignore[arg-type]
            tk.Frame(fond, background=part.couleur).place(
                relwidth=part.nombre / maximum, relheight=1
            )
            ttk.Label(self, text=str(part.nombre), style="Fort.TLabel").grid(
                column=2, sticky="e", padx=px(self, 20), **espace  # type: ignore[arg-type]
            )
            ttk.Label(self, text=part.detail, style="Discret.TLabel").grid(
                column=3, sticky="e", **espace  # type: ignore[arg-type]
            )


class RangeeComptes(ttk.Frame):
    """Cartes des comptes du client, puis une case pour aller plus loin."""

    PLACES = 3

    def __init__(
        self,
        parent: tk.Misc,
        ouvrir_compte: Callable[[], None],
        voir_comptes: Callable[[], None],
        choisir: Callable[[int], None],
    ) -> None:
        super().__init__(parent)
        self._ouvrir_compte, self._voir_comptes = ouvrir_compte, voir_comptes
        self._choisir = choisir

    def definir(self, fiches: list[FicheCompte]) -> None:
        """Affiche les comptes ; au-delà de trois, la dernière case mène à la liste."""
        for ancienne in self.winfo_children():
            ancienne.destroy()
        trop = len(fiches) > self.PLACES
        for fiche in fiches[: self.PLACES - trop]:
            carte = CarteCompte(
                self, PETITE_CARTE, FOND, lambda f=fiche: self._choisir(f.id)  # type: ignore[misc]
            )
            carte.definir(fiche)
            carte.pack(side="left", padx=(0, px(self, 10)))
        if trop:
            self._case(f"Voir mes {len(fiches)} comptes", "carte", self._voir_comptes)
        elif len(fiches) < self.PLACES:
            self._case("Nouveau compte", "plus", self._ouvrir_compte)

    def _case(self, texte: str, image: str, action: Callable[[], None]) -> None:
        largeur, hauteur = PETITE_CARTE
        cadre = ttk.Frame(self, width=px(self, largeur), height=px(self, hauteur))
        cadre.pack_propagate(False)
        cadre.pack(side="left", pady=px(self, 3), padx=px(self, 3))
        ttk.Button(
            cadre, text=texte, compound="top", style="PageDiscret.TButton", command=action,
            image=icone(self, image, px(self, 24), BLEU),
        ).pack(fill="both", expand=True)
