"""Mise en page commune à tous les documents PDF."""

import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

from fpdf import FPDF
from fpdf.enums import XPos, YPos
from fpdf.fonts import FontFace

ENCRE = "#131c3f"
BLEU = "#2f4fe0"
SARCELLE = "#0b6e6b"
ORANGE = "#c96a00"
GRIS = "#57607c"
FILET = "#e2e6f1"
FOND = "#f3f5fb"
BLANC = "#ffffff"
COULEURS_COMPTES = {"COURANT": ENCRE, "LIVRET_A": BLEU, "PEL": SARCELLE}
COULEURS_LETTRE = {ENCRE: "#2b3354", BLEU: "#4a66e4", SARCELLE: "#2a807e"}

POLICE = "helvetica"
ENCODAGE = "windows-1252"
MARGE = 18.0
MENTION = "KampusBank est une banque fictive : ce document n'a aucune valeur légale."


def imprimable(texte: str) -> str:
    """Remplace les caractères absents des polices standard du PDF (« ř » devient « r »)."""
    texte = texte.replace("−", "-").replace("\u202f", "\xa0")
    resultat = ""
    for caractere in texte:
        try:
            caractere.encode(ENCODAGE)
            resultat += caractere
        except UnicodeEncodeError:
            simple = unicodedata.normalize("NFKD", caractere).encode("ascii", "ignore").decode()
            resultat += simple or "?"
    return resultat


@dataclass(frozen=True)
class Colonne:
    """Colonne d'un tableau ; `largeur` est en millimètres."""

    titre: str
    largeur: float
    a_droite: bool = False


class Document(FPDF):
    """Page A4 avec l'en-tête et le pied de page de KampusBank."""

    def __init__(self, titre: str, sous_titre: str, edite_le: datetime) -> None:
        super().__init__(format="A4")
        self.core_fonts_encoding = ENCODAGE
        self._edite_le = edite_le
        self.set_title(imprimable(titre))
        self.set_author("KampusBank")
        self.set_lang("fr")
        self.set_creation_date(edite_le.astimezone())
        self.set_margins(MARGE, MARGE)
        self.set_auto_page_break(True, margin=24)
        self.c_margin = 0  # les textes s'alignent sur les formes
        self.add_page()
        self.ecrire(titre, 20, gras=True)
        self.ecrire(sous_titre, 10.5, GRIS)
        self.ln(6)

    def normalize_text(self, text: str) -> str:
        """Évite qu'un nom écrit avec un caractère rare empêche de créer le document."""
        return super().normalize_text(imprimable(text))

    # --- en-tête et pied de page, appelés par FPDF sur chaque page ---

    def header(self) -> None:
        """Dessine le logo et la date d'édition."""
        self.set_fill_color(BLEU)
        self.rect(MARGE, 12, 10, 10, style="F", round_corners=True, corner_radius=2.4)
        self.lettre_k(MARGE, 12, 10, BLANC)
        self.style(12, ENCRE, gras=True)
        self.set_xy(MARGE + 13, 12)
        self.cell(60, 10, "KampusBank")
        self.style(9, GRIS)
        self.set_xy(-MARGE - 80, 12)
        self.cell(80, 10, f"Édité le {self._edite_le:%d/%m/%Y à %H:%M}", align="R")
        self.set_xy(MARGE, 32)

    def footer(self) -> None:
        """Écrit la mention et le numéro de page."""
        self.set_xy(MARGE, -15)
        self.style(8, GRIS)
        self.cell(140, 5, MENTION)
        self.set_x(-MARGE - 30)
        self.cell(30, 5, f"Page {self.page_no()} / {{nb}}", align="R")

    def lettre_k(self, x: float, y: float, cote: float, couleur: str) -> None:
        """Trace le K du logo dans un carré."""
        with self.local_context(
            draw_color=couleur, line_width=0.13 * cote, stroke_cap_style="round"
        ):
            for x1, y1, x2, y2 in (
                (0.36, 0.26, 0.36, 0.74), (0.64, 0.26, 0.38, 0.52), (0.46, 0.46, 0.66, 0.74),
            ):
                self.line(x + x1 * cote, y + y1 * cote, x + x2 * cote, y + y2 * cote)

    # --- textes ---

    def style(self, taille: float, couleur: str = ENCRE, gras: bool = False) -> None:
        """Choisit la police du texte qui suit."""
        self.set_font(POLICE, "B" if gras else "", taille)
        self.set_text_color(couleur)

    def ecrire(
        self, texte: str, taille: float = 10, couleur: str = ENCRE, gras: bool = False
    ) -> None:
        """Écrit un paragraphe sur toute la largeur."""
        self.style(taille, couleur, gras)
        self.multi_cell(
            0, taille * 0.5, texte, align="L", new_x=XPos.LMARGIN, new_y=YPos.NEXT
        )

    def ajuster(self, texte: str, largeur: float) -> str:
        """Raccourcit un texte trop long pour sa place."""
        if self.get_string_width(texte) <= largeur:
            return texte
        while texte and self.get_string_width(texte + "…") > largeur:
            texte = texte[:-1]
        return texte.rstrip() + "…"

    def section(self, titre: str, hauteur: float = 40) -> None:
        """Écrit un titre, sur une nouvelle page s'il reste moins de `hauteur` mm."""
        if self.will_page_break(hauteur):
            self.add_page()
        self.ln(3)
        self.ecrire(titre, 13, gras=True)
        self.ln(3)

    # --- blocs ---

    def informations(self, valeurs: dict[str, str]) -> None:
        """Affiche des lignes « libellé, valeur »."""
        for libelle, valeur in valeurs.items():
            self.style(10, GRIS)
            self.cell(44, 7, libelle)
            self.style(10, gras=True)
            self.multi_cell(0, 7, valeur, align="L", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(3)

    def chiffres(self, valeurs: dict[str, str]) -> None:
        """Affiche des chiffres importants côte à côte."""
        ecart, haut = 4.0, self.get_y()
        largeur = (self.epw - ecart * (len(valeurs) - 1)) / len(valeurs)
        for rang, (libelle, valeur) in enumerate(valeurs.items()):
            x = MARGE + rang * (largeur + ecart)
            self.set_fill_color(FOND)
            self.rect(x, haut, largeur, 19, style="F", round_corners=True, corner_radius=2.5)
            self.style(8.5, GRIS)
            self.set_xy(x + 3, haut + 3)
            self.cell(largeur - 6, 5, libelle)
            self.style(13, gras=True)
            self.set_xy(x + 3, haut + 9)
            self.cell(largeur - 6, 7, valeur)
        self.set_xy(MARGE, haut + 24)

    def tableau(
        self, colonnes: Sequence[Colonne], lignes: Sequence[Sequence[str]], vide: str
    ) -> None:
        """Affiche un tableau ; l'en-tête est répété sur chaque page."""
        if not lignes:
            self.ecrire(vide, 10, GRIS)
            return
        self.style(9)
        self.set_fill_color(BLANC)
        self.set_draw_color(FILET)
        self.set_line_width(0.2)
        with self.table(
            borders_layout="HORIZONTAL_LINES",
            col_widths=tuple(c.largeur for c in colonnes),
            headings_style=FontFace(emphasis="BOLD", color=GRIS, fill_color=FOND),
            line_height=4.6,
            padding=1.8,
            text_align=tuple("RIGHT" if c.a_droite else "LEFT" for c in colonnes),
            width=self.epw,
        ) as table:
            table.row([c.titre for c in colonnes])
            for ligne in lignes:
                table.row(ligne)
        self.ln(4)

    def carte_compte(self, code: str, type_compte: str, montant: str, iban: str) -> None:
        """Dessine un compte comme la carte bancaire de l'application."""
        x, y, largeur, hauteur = MARGE, self.get_y(), 85.6, 50.0
        couleur = COULEURS_COMPTES.get(code, ENCRE)
        self.set_fill_color(couleur)
        self.rect(x, y, largeur, hauteur, style="F", round_corners=True, corner_radius=4)
        with self.rect_clip(x, y, largeur, hauteur):
            self.lettre_k(x + 27, y - 14, 78, COULEURS_LETTRE[couleur])
        for haut, taille, texte in ((7, 12, type_compte), (21, 18, montant), (38, 9.5, iban)):
            self.style(taille, BLANC, gras=haut != 38)
            self.set_xy(x + 7, y + haut)
            self.cell(largeur - 14, 6, texte)
        self.set_xy(MARGE, y + hauteur + 8)
