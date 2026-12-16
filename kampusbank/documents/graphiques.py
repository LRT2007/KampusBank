"""Graphiques des documents PDF."""

from collections.abc import Sequence
from decimal import Decimal

from kampusbank.documents.base import BLEU, ENCRE, FILET, FOND, GRIS, MARGE, ORANGE, Document
from kampusbank.domaine.montants import euros, graduations

PLACE_LEGENDE = 18.0
HAUTEUR = 48.0


def _axes(document: Document, maximum: Decimal) -> tuple[float, float]:
    """Trace les lignes de repère ; renvoie l'ordonnée du zéro et les millimètres par euro."""
    valeurs = graduations(maximum)
    bas = document.get_y() + HAUTEUR
    unite = HAUTEUR / valeurs[-1]
    document.set_draw_color(FILET)
    document.set_line_width(0.2)
    document.style(8, GRIS)
    for valeur in valeurs:
        y = bas - valeur * unite
        document.line(MARGE + PLACE_LEGENDE, y, MARGE + document.epw, y)
        document.set_xy(MARGE, y - 2)
        document.cell(PLACE_LEGENDE - 2, 4, f"{euros(Decimal(valeur))[:-5]} €", align="R")
    return bas, unite


def barres(document: Document, mois: Sequence[tuple[str, Decimal, Decimal]]) -> None:
    """Deux barres par mois : les dépôts et les retraits."""
    for rang, (libelle, couleur) in enumerate((("Dépôts", BLEU), ("Retraits", ORANGE))):
        x = MARGE + PLACE_LEGENDE + rang * 26
        document.set_fill_color(couleur)
        document.rect(x, document.get_y() + 0.8, 3, 3, style="F")
        document.style(9, GRIS)
        document.set_x(x + 4.5)
        document.cell(20, 4.6, libelle)
    document.ln(8)
    bas, unite = _axes(document, max((max(d, r) for _, d, r in mois), default=Decimal(0)))
    pas = (document.epw - PLACE_LEGENDE) / max(1, len(mois))
    largeur = min(8.0, pas / 3)
    for rang, (nom, depots, retraits) in enumerate(mois):
        centre = MARGE + PLACE_LEGENDE + (rang + 0.5) * pas
        for x, montant, couleur in (
            (centre - largeur - 0.3, depots, BLEU), (centre + 0.3, retraits, ORANGE),
        ):
            hauteur = float(montant) * unite
            document.set_fill_color(couleur)
            document.rect(x, bas - hauteur, largeur, hauteur, style="F")
        document.style(8, GRIS)
        document.set_xy(centre - pas / 2, bas + 1.5)
        document.cell(pas, 4, nom, align="C")
    document.set_xy(MARGE, bas + 10)


def courbe(document: Document, points: Sequence[tuple[str, Decimal]]) -> None:
    """Solde après chaque étape, en paliers."""
    if not points:
        document.ecrire("Aucune opération pour le moment.", 10, GRIS)
        return
    bas, unite = _axes(document, max(solde for _, solde in points))
    gauche, droite = MARGE + PLACE_LEGENDE, MARGE + document.epw
    pas = (droite - gauche) / len(points)
    trace: list[tuple[float, float]] = []
    for rang, (_, solde) in enumerate(points):
        y = bas - float(solde) * unite
        trace += [(gauche + rang * pas, y), (gauche + (rang + 1) * pas, y)]
    document.set_fill_color("#eaeefd")
    document.polygon([(gauche, bas), *trace, (droite, bas)], style="F")
    with document.local_context(draw_color=BLEU, line_width=0.6, stroke_join_style="round"):
        document.polyline(trace)
    document.style(8, GRIS)
    document.set_xy(gauche, bas + 1.5)
    document.cell(40, 4, points[0][0])
    document.set_xy(droite - 40, bas + 1.5)
    document.cell(40, 4, points[-1][0], align="R")
    document.set_xy(MARGE, bas + 10)


def repartition(document: Document, parts: Sequence[tuple[str, Decimal, str, str]]) -> None:
    """Une barre horizontale par ligne « libellé, valeur, texte, couleur »."""
    maximum = max((valeur for _, valeur, _, _ in parts), default=Decimal(0)) or Decimal(1)
    place_nom, place_texte = 42.0, 46.0
    place = document.epw - place_nom - place_texte
    for nom, valeur, texte, couleur in parts:
        y = document.get_y()
        document.style(9.5, ENCRE)
        document.cell(place_nom, 7, document.ajuster(nom, place_nom - 3))
        document.set_fill_color(FOND)
        document.rect(MARGE + place_nom, y + 1.5, place, 4, style="F")
        if valeur > 0:
            document.set_fill_color(couleur)
            longueur = place * float(valeur / maximum)
            document.rect(MARGE + place_nom, y + 1.5, longueur, 4, style="F")
        document.set_xy(MARGE + place_nom + place, y)
        document.style(9.5, GRIS)
        document.cell(place_texte, 7, texte, align="R")
        document.set_xy(MARGE, y + 7.5)
    document.ln(2)
