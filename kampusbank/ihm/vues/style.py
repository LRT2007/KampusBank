"""Apparence de l'application : couleurs, polices et styles ttk.

Chaque couleur de texte a un contraste d'au moins 4,5 sur son fond, et chaque bordure de champ
un contraste d'au moins 3 (WCAG 2.2, niveau AA).
"""

import sys
import tkinter as tk
from tkinter import ttk
from typing import Any

from kampusbank.ihm.vues.dessin import Anneau, rectangle

ENCRE = "#131c3f"
BLEU = "#2f4fe0"
BLEU_FONCE = "#2139b0"
BLEU_PALE = "#eaeefd"
SARCELLE = "#0b6e6b"
SOLEIL = "#ffc53d"
ORANGE = "#c96a00"
FOND = "#f3f5fb"
BLANC = "#ffffff"
SURVOL = "#f7f8fd"
BORDURE = "#e2e6f1"
BORDURE_CHAMP = "#8189a3"
TEXTE = "#1a2342"
GRIS = "#57607c"
GRIS_PALE = "#eceef5"
VERT = "#0c6b45"
VERT_PALE = "#e2f5ec"
ROUGE = "#b3261e"
ROUGE_PALE = "#fdecea"

POLICE = "Segoe UI"
POLICE_FORTE = "Segoe UI Semibold"
CORPS = (POLICE, 11)
CORPS_FORT = (POLICE_FORTE, 11)
PETIT = (POLICE, 10)
PETIT_FORT = (POLICE_FORTE, 10)
SECTION = (POLICE_FORTE, 13)
TITRE = (POLICE_FORTE, 21)
CHIFFRE = (POLICE_FORTE, 25)

RAYON = 8
RAYON_CARTE = 14

Fond = tuple[str, tuple[Anneau, ...]]


def activer_nettete() -> None:
    """Évite le texte flou sous Windows quand l'affichage est agrandi (125 %, 150 %...)."""
    if sys.platform == "win32":
        import ctypes

        ctypes.windll.shcore.SetProcessDpiAwareness(1)


def echelle(widget: tk.Misc) -> float:
    """Agrandissement de l'écran : 1 pour 100 %, 1,25 pour 125 %."""
    return max(1.0, widget.winfo_fpixels("1i") / 96)


def px(widget: tk.Misc, longueur: float) -> int:
    """Convertit une longueur prévue pour un écran à 100 % en pixels réels."""
    return round(longueur * echelle(widget))


def _emboiter(*elements: str) -> Any:
    """Disposition ttk où chaque élément contient le suivant."""
    contenu: Any = []
    for nom in reversed(elements):
        options: dict[str, Any] = {"sticky": "nswe", "expand": "1"}
        if contenu:
            options["children"] = contenu
        contenu = [(nom, options)]
    return contenu


def _bord(couleur: str, epaisseur: float = 1) -> tuple[Anneau, ...]:
    return ((epaisseur, couleur),)


class Theme:
    """Crée les styles ttk de l'application."""

    def __init__(self, racine: tk.Misc) -> None:
        self._racine = racine
        self._style = ttk.Style(racine)
        self._style.theme_use("clam")
        self._style.configure(".", background=FOND, foreground=TEXTE, font=CORPS)
        self._cadres()
        self._textes()
        self._boutons()
        self._champs()
        self._defilement()

    def _fond_arrondi(
        self,
        nom: str,
        derriere: str,
        rayon: int,
        base: Fond,
        etats: dict[str, Fond] | None = None,
    ) -> None:
        """Crée un fond arrondi que ttk étire ; chaque état peut avoir le sien."""
        rayon = px(self._racine, rayon)

        def image(fond: Fond) -> tk.PhotoImage:
            # Grande image opaque : ttk répète son centre, une petite serait très lente.
            return rectangle(self._racine, 400, 120, rayon, fond[0], fond[1], derriere)

        self._style.element_create(
            nom, "image", image(base), *((e, image(f)) for e, f in (etats or {}).items()),
            border=rayon + 3, padding=0, sticky="nswe", width=2 * rayon + 8, height=2 * rayon + 8,
        )

    def _cadres(self) -> None:
        for nom, fond in (("Blanc", BLANC), ("Encre", ENCRE), ("Trait", BORDURE)):
            self._style.configure(f"{nom}.TFrame", background=fond)
        for nom, fond, bordure, derriere, rayon in (
            ("Carte", BLANC, BORDURE, FOND, RAYON_CARTE),
            ("Segments", GRIS_PALE, GRIS_PALE, BLANC, RAYON + 2),
            ("Succes", VERT_PALE, "#a9dcc4", BLANC, RAYON),
            ("Erreur", ROUGE_PALE, "#f0b9b4", BLANC, RAYON),
        ):
            self._fond_arrondi(f"{nom}.fond", derriere, rayon, (fond, _bord(bordure)))
            self._style.layout(f"{nom}.TFrame", _emboiter(f"{nom}.fond"))
            self._style.configure(f"{nom}.TFrame", background=fond)

    def _textes(self) -> None:
        for nom, fond, couleur, police in (
            ("Titre", FOND, ENCRE, TITRE),
            ("Aide", FOND, GRIS, CORPS),
            ("Corps", BLANC, TEXTE, CORPS),
            ("Fort", BLANC, TEXTE, CORPS_FORT),
            ("Section", BLANC, ENCRE, SECTION),
            ("Discret", BLANC, GRIS, PETIT),
            ("Champ", BLANC, TEXTE, PETIT_FORT),
            ("Chiffre", BLANC, ENCRE, CHIFFRE),
            ("ChiffreErreur", BLANC, ROUGE, (POLICE_FORTE, 17)),
            ("Total", FOND, ENCRE, (POLICE_FORTE, 27)),
            ("Marque", BLANC, ENCRE, (POLICE_FORTE, 14)),
            ("MarqueEncre", ENCRE, BLANC, (POLICE_FORTE, 15)),
            ("Slogan", ENCRE, BLANC, (POLICE_FORTE, 20)),
            ("Succes", VERT_PALE, VERT, CORPS),
            ("Erreur", ROUGE_PALE, ROUGE, CORPS),
        ):
            self._style.configure(
                f"{nom}.TLabel", background=fond, foreground=couleur, font=police,
                space=px(self._racine, 10),
            )

    def _marge(self, horizontale: int, verticale: int) -> tuple[int, int]:
        return px(self._racine, horizontale), px(self._racine, verticale)

    def _bouton(
        self,
        nom: str,
        texte: str,
        base: Fond,
        survol: Fond,
        focus: Fond,
        derriere: str = BLANC,
        **options: Any,
    ) -> None:
        etats = {"pressed": survol, "focus": focus, "selected": survol, "active": survol}
        self._fond_arrondi(f"{nom}.fond", derriere, RAYON, base, etats)
        self._style.layout(nom, _emboiter(f"{nom}.fond", "Button.padding", "Button.label"))
        self._style.configure(nom, **{
            "background": derriere, "foreground": texte, "padding": self._marge(18, 10),
            "anchor": "center", "font": CORPS_FORT, "space": px(self._racine, 8), **options,
        })
        self._style.map(nom, background=[("active", derriere)])

    def _boutons(self) -> None:
        anneau = _bord(BLEU, 2)
        double = ((2.0, ENCRE), (1.5, BLANC))
        for nom, derriere in (("TButton", BLANC), ("Page.TButton", FOND)):
            self._bouton(
                nom, BLANC, (BLEU, ()), (BLEU_FONCE, ()), (BLEU, double), derriere
            )
        for nom, derriere in (("Discret.TButton", BLANC), ("PageDiscret.TButton", FOND)):
            self._bouton(
                nom, ENCRE, (BLANC, _bord("#b9c0d6")), (BLEU_PALE, _bord(BLEU)),
                (BLANC, anneau), derriere,
            )
        self._bouton(
            "Danger.TButton", ROUGE, (BLANC, _bord("#e2a9a4")), (ROUGE_PALE, _bord(ROUGE)),
            (BLANC, _bord(ROUGE, 2)),
        )
        self._bouton(
            "DangerPlein.TButton", BLANC, (ROUGE, ()), ("#8c1d17", ()), (ROUGE, double)
        )
        self._bouton(
            "Menu.TButton", GRIS, (BLANC, ()), (BLEU_PALE, ()), (BLANC, anneau),
            anchor="w", padding=self._marge(14, 11), font=CORPS,
        )
        self._bouton(
            "Segment.TButton", GRIS, (GRIS_PALE, ()), (BLANC, _bord("#c9cfe2")),
            (BLANC, anneau), GRIS_PALE, padding=self._marge(10, 8),
        )
        self._bouton(
            "Icone.TButton", GRIS, (BLANC, ()), (GRIS_PALE, ()), (BLANC, anneau),
            padding=self._marge(6, 6),
        )
        self._bouton(
            "Lien.TButton", BLEU, (BLANC, ()), (BLEU_PALE, ()), (BLANC, anneau),
            padding=self._marge(10, 5), font=PETIT_FORT,
        )
        self._style.map(
            "Menu.TButton",
            foreground=[("selected", BLEU_FONCE), ("active", BLEU_FONCE)],
            font=[("selected", CORPS_FORT)],
        )
        self._style.map(
            "Segment.TButton", foreground=[("selected", ENCRE), ("active", ENCRE)]
        )

    def _champs(self) -> None:
        style = self._style
        self._fond_arrondi(
            "Champ.fond", BLANC, RAYON, (BLANC, _bord(BORDURE_CHAMP)),
            {"focus": (BLANC, _bord(BLEU, 2))},
        )
        style.layout("TEntry", _emboiter("Champ.fond", "Entry.padding", "Entry.textarea"))
        fleche = ("Combobox.downarrow", {"side": "right", "sticky": ""})
        dedans = [fleche, ("Combobox.textarea", {"sticky": "nswe", "expand": "1"})]
        liste: Any = [("Champ.fond", {"sticky": "nswe", "children": [
            ("Combobox.padding", {"sticky": "nswe", "expand": "1", "children": dedans}),
        ]})]
        style.layout("TCombobox", liste)
        style.configure("TEntry", background=BLANC, padding=self._marge(12, 10))
        style.configure(
            "TCombobox", background=BLANC, padding=self._marge(12, 10), arrowcolor=ENCRE,
            arrowsize=px(self._racine, 14), bordercolor=BLANC, lightcolor=BLANC,
            darkcolor=BLANC,
        )
        style.map(
            "TCombobox",
            background=[("active", BLANC)],
            selectbackground=[("readonly", BLANC)],
            selectforeground=[("readonly", TEXTE)],
        )
        for option, valeur in (
            ("background", BLANC),
            ("foreground", TEXTE),
            ("selectBackground", BLEU),
            ("selectForeground", BLANC),
            ("font", f"{{{POLICE}}} 11"),
        ):
            self._racine.option_add(f"*TCombobox*Listbox.{option}", valeur)

    def _defilement(self) -> None:
        poignee = "#b4bbd1"
        self._style.layout(
            "Vertical.TScrollbar",
            _emboiter("Vertical.Scrollbar.trough", "Vertical.Scrollbar.thumb"),
        )
        self._style.configure(
            "Vertical.TScrollbar", background=poignee, troughcolor=BLANC, bordercolor=BLANC,
            lightcolor=poignee, darkcolor=poignee, gripcount=0, arrowsize=px(self._racine, 7),
        )
        self._style.map("Vertical.TScrollbar", background=[("active", BORDURE_CHAMP)])
