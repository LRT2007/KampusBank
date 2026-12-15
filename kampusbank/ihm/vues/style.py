"""Apparence de l'application : couleurs, images arrondies et styles ttk."""

import base64
import math
import struct
import sys
import tkinter as tk
import zlib
from tkinter import ttk
from typing import Any

BLEU = "#14365c"
BLEU_VIF = "#1f5f9e"
BLEU_PALE = "#e6edf5"
BLEU_MENU = "#28507e"
FOND = "#eef2f7"
BLANC = "#ffffff"
BORDURE = "#d5dee8"
TEXTE = "#1b2a3b"
GRIS = "#5b6b7e"
GRIS_CLAIR = "#b9c6d4"
ROUGE = "#b3392f"
POLICE = "Segoe UI"
RAYON = 7

Couleur = tuple[float, float, float]


def activer_nettete() -> None:
    """Évite le texte flou sous Windows quand l'affichage est agrandi (125 %, 150 %...)."""
    if sys.platform == "win32":
        import ctypes

        ctypes.windll.shcore.SetProcessDpiAwareness(1)


def echelle(widget: tk.Misc) -> float:
    """Agrandissement de l'écran : 1 pour 100 %, 1,25 pour 125 %."""
    return max(1.0, widget.winfo_fpixels("1i") / 96)


def _rvb(couleur: str) -> Couleur:
    rouge, vert, bleu = (int(couleur[i : i + 2], 16) for i in (1, 3, 5))
    return rouge, vert, bleu


def _melange(a: Couleur, b: Couleur, part: float) -> Couleur:
    """Mélange deux couleurs ; part = 1 donne la seconde."""
    rouge, vert, bleu = (x + (y - x) * part for x, y in zip(a, b, strict=True))
    return rouge, vert, bleu


def _couverture(distance: float) -> float:
    """Part d'un pixel couverte par une forme, pour lisser les bords."""
    return min(1.0, max(0.0, 0.5 - distance))


def _image(racine: tk.Misc, lignes: list[bytes]) -> tk.PhotoImage:
    """Crée une image PNG à partir de lignes de pixels (rouge, vert, bleu, opacité)."""
    def bloc(nom: bytes, contenu: bytes) -> bytes:
        controle = struct.pack(">I", zlib.crc32(nom + contenu))
        return struct.pack(">I", len(contenu)) + nom + contenu + controle

    taille = struct.pack(">IIBBBBB", len(lignes[0]) // 4, len(lignes), 8, 6, 0, 0, 0)
    png = (
        b"\x89PNG\r\n\x1a\n"
        + bloc(b"IHDR", taille)
        + bloc(b"IDAT", zlib.compress(b"".join(b"\0" + ligne for ligne in lignes)))
        + bloc(b"IEND", b"")
    )
    return tk.PhotoImage(master=racine, data=base64.b64encode(png))


def _pixel(couleur: Couleur, opacite: float = 1.0) -> bytes:
    return bytes([*(round(c) for c in couleur), round(opacite * 255)])


def _distance_carre(x: float, y: float, taille: int, rayon: float) -> float:
    """Distance au bord d'un carré arrondi (négative à l'intérieur)."""
    centre = taille / 2
    dx, dy = (max(abs(v - centre) - centre + rayon, 0.0) for v in (x, y))
    return math.hypot(dx, dy) - rayon


def _arrondi(racine: tk.Misc, fond: str, bordure: str, derriere: str) -> tk.PhotoImage:
    """Rectangle aux coins arrondis, que ttk adapte à la taille du composant.

    L'image est grande et opaque : ttk répète son centre, et une petite image
    transparente rendrait l'affichage très lent.
    """
    taille = 2 * RAYON + 4
    interieur, contour, exterieur = _rvb(fond), _rvb(bordure), _rvb(derriere)

    def pixel(x: int, y: int) -> bytes:
        distance = _distance_carre(x + 0.5, y + 0.5, taille, RAYON)
        couleur = _melange(contour, interieur, _couverture(distance + 1))
        return _pixel(_melange(exterieur, couleur, _couverture(distance)))

    def etirer(morceaux: list[bytes], longueur: int) -> list[bytes]:
        milieu = taille // 2
        ajout = [morceaux[milieu]] * (longueur - taille)
        return morceaux[:milieu] + ajout + morceaux[milieu:]

    lignes = [
        b"".join(etirer([pixel(x, y) for x in range(taille)], 400)) for y in range(taille)
    ]
    return _image(racine, etirer(lignes, 120))


def logo(racine: tk.Misc, taille: int, fond: str, trait: str) -> tk.PhotoImage:
    """Logo de KampusBank : un K dans un carré arrondi."""
    segments = ((0.36, 0.26, 0.36, 0.74), (0.64, 0.26, 0.38, 0.52), (0.46, 0.46, 0.66, 0.74))

    def distance_segment(x: float, y: float, s: tuple[float, float, float, float]) -> float:
        ax, ay, bx, by = (v * taille for v in s)
        longueur = (bx - ax) ** 2 + (by - ay) ** 2
        t = min(1.0, max(0.0, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / longueur))
        return math.hypot(x - ax - t * (bx - ax), y - ay - t * (by - ay))

    def pixel(x: float, y: float) -> bytes:
        lettre = min(distance_segment(x, y, s) for s in segments) - taille * 0.05
        couleur = _melange(_rvb(fond), _rvb(trait), _couverture(lettre))
        return _pixel(couleur, _couverture(_distance_carre(x, y, taille, taille * 0.24)))

    return _image(racine, [
        b"".join(pixel(x + 0.5, y + 0.5) for x in range(taille)) for y in range(taille)
    ])


def _emboiter(*elements: str) -> Any:
    """Disposition ttk où chaque élément contient le suivant."""
    contenu: Any = []
    for nom in reversed(elements):
        options: dict[str, Any] = {"sticky": "nswe", "expand": "1"}
        if contenu:
            options["children"] = contenu
        contenu = [(nom, options)]
    return contenu


class Theme:
    """Thème graphique. Il garde les images : sans référence, Tkinter les efface."""

    def __init__(self, racine: tk.Misc) -> None:
        self._racine = racine
        self._images: list[tk.PhotoImage] = []
        self._style = ttk.Style(racine)
        self._style.theme_use("clam")
        self._style.configure(".", background=FOND, foreground=TEXTE, font=(POLICE, 10))
        self._textes()
        self._boutons()
        self._champs()
        self._tableaux()

    def _fond_arrondi(
        self,
        nom: str,
        derriere: str,
        base: tuple[str, str],
        etats: dict[str, tuple[str, str]] | None = None,
    ) -> None:
        """Crée un fond arrondi ; chaque état a sa paire (fond, bordure)."""
        normale = _arrondi(self._racine, *base, derriere)
        variantes = {
            e: _arrondi(self._racine, *c, derriere) for e, c in (etats or {}).items()
        }
        self._images += [normale, *variantes.values()]
        self._style.element_create(
            nom, "image", normale, *variantes.items(), border=RAYON + 1, sticky="nswe",
            width=2 * RAYON + 4, height=2 * RAYON + 4,
        )

    def _textes(self) -> None:
        style = self._style
        style.configure("Blanc.TFrame", background=BLANC)
        style.configure("Bleu.TFrame", background=BLEU)
        self._fond_arrondi("Carte.fond", FOND, (BLANC, BORDURE))
        style.layout("Carte.TFrame", _emboiter("Carte.fond"))
        for nom, fond, couleur, police in (
            ("Titre", FOND, BLEU, (POLICE, 18, "bold")),
            ("Aide", FOND, GRIS, (POLICE, 10)),
            ("Carte", BLANC, TEXTE, (POLICE, 10)),
            ("CarteTitre", BLANC, BLEU, (POLICE, 12, "bold")),
            ("CarteAide", BLANC, GRIS, (POLICE, 10)),
            ("Champ", BLANC, GRIS, (POLICE, 9)),
            ("Chiffre", BLANC, BLEU, (POLICE, 20, "bold")),
            ("Marque", BLEU, BLANC, (POLICE, 15, "bold")),
            ("GrandeMarque", BLEU, BLANC, (POLICE, 28, "bold")),
            ("Slogan", BLEU, "#c8d6e6", (POLICE, 12)),
        ):
            style.configure(f"{nom}.TLabel", background=fond, foreground=couleur, font=police)

    def _bouton(
        self,
        nom: str,
        texte: str,
        base: tuple[str, str],
        survol: tuple[str, str],
        derriere: str = BLANC,
    ) -> None:
        etats = dict.fromkeys(("pressed", "selected", "active", "focus"), survol)
        self._fond_arrondi(f"{nom}.fond", derriere, base, etats)
        self._style.layout(nom, _emboiter(f"{nom}.fond", "Button.padding", "Button.label"))
        self._style.configure(
            nom, background=derriere, foreground=texte, padding=(16, 8), anchor="center",
            font=(POLICE, 10, "bold"),
        )
        self._style.map(nom, background=[("active", derriere)])

    def _boutons(self) -> None:
        self._bouton("TButton", BLANC, (BLEU_VIF, BLEU_VIF), (BLEU, BLEU))
        self._bouton("Discret.TButton", BLEU, (BLANC, GRIS_CLAIR), (BLEU_PALE, BLEU_VIF))
        self._bouton("Danger.TButton", ROUGE, (BLANC, "#e3bcb8"), ("#fbeceb", ROUGE))
        self._bouton("Menu.TButton", "#d6e1ed", (BLEU, BLEU), (BLEU_MENU, BLEU_MENU), BLEU)
        self._style.configure(
            "Menu.TButton", anchor="w", padding=(14, 10), font=(POLICE, 11)
        )
        self._style.map("Menu.TButton", foreground=[("selected", BLANC), ("active", BLANC)])

    def _champs(self) -> None:
        style = self._style
        self._fond_arrondi(
            "Champ.fond", BLANC, (BLANC, GRIS_CLAIR), {"focus": (BLANC, BLEU_VIF)}
        )
        style.layout("TEntry", _emboiter("Champ.fond", "Entry.padding", "Entry.textarea"))
        fleche = ("Combobox.downarrow", {"side": "right", "sticky": ""})
        texte = _emboiter("Combobox.padding", "Combobox.textarea")
        liste: Any = [("Champ.fond", {"sticky": "nswe", "children": [fleche, *texte]})]
        style.layout("TCombobox", liste)
        style.configure("TEntry", background=BLANC, padding=(9, 7))
        style.configure(
            "TCombobox", background=BLANC, padding=(9, 7), arrowcolor=BLEU, arrowsize=16,
            bordercolor=BLANC, lightcolor=BLANC, darkcolor=BLANC,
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
            ("selectBackground", BLEU_VIF),
            ("selectForeground", BLANC),
            ("font", f"{{{POLICE}}} 10"),
        ):
            self._racine.option_add(f"*TCombobox*Listbox.{option}", valeur)

    def _tableaux(self) -> None:
        style = self._style
        style.layout("Treeview", _emboiter("Treeview.treearea"))
        style.configure(
            "Treeview", background=BLANC, fieldbackground=BLANC,
            rowheight=round(30 * echelle(self._racine)),
        )
        style.map(
            "Treeview", background=[("selected", "#d3e3f4")], foreground=[("selected", BLEU)]
        )
        style.configure(
            "Treeview.Heading", background=BLEU_PALE, foreground=BLEU, relief="flat",
            padding=(4, 7), font=(POLICE, 9, "bold"), bordercolor=BLEU_PALE,
            lightcolor=BLEU_PALE, darkcolor=BLEU_PALE,
        )
        style.map("Treeview.Heading", background=[("active", BLEU_PALE)])
        for sens in ("Vertical", "Horizontal"):
            nom = f"{sens}.TScrollbar"
            style.layout(
                nom, _emboiter(f"{sens}.Scrollbar.trough", f"{sens}.Scrollbar.thumb")
            )
            style.configure(
                nom, background=GRIS_CLAIR, troughcolor=BLANC, bordercolor=BLANC,
                lightcolor=GRIS_CLAIR, darkcolor=GRIS_CLAIR, gripcount=0, arrowsize=10,
            )
            style.map(nom, background=[("active", GRIS)])
