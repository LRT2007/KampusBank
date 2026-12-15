"""Composants graphiques réutilisables."""

import tkinter as tk
from collections.abc import Callable, Sequence
from tkinter import messagebox, ttk

from kampusbank.ihm.vues.style import BLANC, BLEU, GRIS, POLICE, ROUGE, echelle, logo

RESERVE_DEFILEMENT = 16
COLONNES_A_DROITE = ("Solde", "Montant")
MARGE_DROITE = "\u2003"
COULEURS_STATUTS = {"Bloqué": ROUGE, "Clôturé": GRIS}


class Vue(ttk.Frame):
    """Cadre de base capable d'afficher des messages."""

    def afficher_erreur(self, message: str) -> None:
        """Affiche un message d'erreur."""
        messagebox.showerror("Erreur", message, parent=self)

    def afficher_info(self, message: str) -> None:
        """Affiche une information."""
        messagebox.showinfo("KampusBank", message, parent=self)

    def confirmer(self, question: str) -> bool:
        """Demande une confirmation."""
        return messagebox.askyesno("Confirmation", question, parent=self)


class Menu(ttk.Frame):
    """Menu latéral : chaque bouton affiche une page."""

    def __init__(self, parent: tk.Misc, deconnexion: Callable[[], None]) -> None:
        super().__init__(parent)
        barre = ttk.Frame(self, style="Bleu.TFrame", padding=(14, 22))
        barre.pack(side="left", fill="y")
        self._logo = logo(self, round(34 * echelle(self)), BLANC, BLEU)
        ttk.Label(
            barre, text="  KampusBank", image=self._logo, compound="left", style="Marque.TLabel"
        ).pack(anchor="w", padx=(4, 18), pady=(0, 26))
        self._liens = ttk.Frame(barre, style="Bleu.TFrame")
        self._liens.pack(fill="x")
        ttk.Button(
            barre, text="Déconnexion", style="Menu.TButton", command=deconnexion
        ).pack(side="bottom", fill="x")
        self._zone = ttk.Frame(self, padding=(26, 20))
        self._zone.pack(side="left", fill="both", expand=True)
        self._pages: dict[str, tuple[ttk.Button, ttk.Frame]] = {}

    def ajouter(self, nom: str, aide: str) -> tuple[ttk.Frame, ttk.Label]:
        """Crée une page ; renvoie la page et l'étiquette de son titre."""
        page = ttk.Frame(self._zone)
        titre = ttk.Label(page, text=nom, style="Titre.TLabel")
        titre.pack(anchor="w")
        ttk.Label(page, text=aide, style="Aide.TLabel").pack(anchor="w", pady=(0, 14))
        lien = ttk.Button(
            self._liens, text=nom, style="Menu.TButton", command=lambda: self.montrer(nom)
        )
        lien.pack(fill="x", pady=2)
        self._pages[nom] = (lien, page)
        if len(self._pages) == 1:
            self.montrer(nom)
        return page, titre

    def montrer(self, nom: str) -> None:
        """Affiche une page et met son bouton en évidence."""
        for cle, (lien, page) in self._pages.items():
            lien.state(["selected" if cle == nom else "!selected"])
            if cle == nom:
                page.pack(fill="both", expand=True)
            else:
                page.pack_forget()

    def page_visible(self) -> str:
        """Nom de la page affichée."""
        return next(nom for nom, (_, page) in self._pages.items() if page.winfo_manager())


def carte(parent: tk.Misc, titre: str = "") -> ttk.Frame:
    """Crée un bloc blanc arrondi, avec un titre facultatif."""
    cadre = ttk.Frame(parent, style="Carte.TFrame", padding=(18, 14))
    if titre:
        ttk.Label(cadre, text=titre, style="CarteTitre.TLabel").pack(anchor="w", pady=(0, 8))
    return cadre


class Indicateurs(ttk.Frame):
    """Rangée de cartes « libellé, valeur »."""

    def __init__(self, parent: tk.Misc, libelles: Sequence[str]) -> None:
        super().__init__(parent)
        self._valeurs: list[ttk.Label] = []
        for colonne, libelle in enumerate(libelles):
            bloc = carte(self)
            bloc.grid(row=0, column=colonne, sticky="nsew", padx=(14 if colonne else 0, 0))
            self.columnconfigure(colonne, weight=1, uniform="indicateurs")
            ttk.Label(bloc, text=libelle, style="CarteAide.TLabel").pack(anchor="w")
            valeur = ttk.Label(bloc, style="Chiffre.TLabel")
            valeur.pack(anchor="w")
            self._valeurs.append(valeur)

    def definir(self, *valeurs: str) -> None:
        """Affiche les valeurs, dans l'ordre des libellés."""
        for etiquette, valeur in zip(self._valeurs, valeurs, strict=True):
            etiquette.configure(text=valeur)


class Formulaire(ttk.Frame):
    """Champs de saisie, chacun sous son libellé, répartis sur une ou plusieurs colonnes."""

    def __init__(
        self,
        parent: tk.Misc,
        champs: dict[str, str],
        secrets: Sequence[str] = (),
        colonnes: int = 1,
        largeur: int = 34,
    ) -> None:
        super().__init__(parent, style="Blanc.TFrame")
        self._variables: dict[str, tk.StringVar] = {}
        self._entrees: list[ttk.Entry] = []
        for rang, (cle, libelle) in enumerate(champs.items()):
            ligne, colonne = divmod(rang, colonnes)
            marge = (16 if colonne else 0, 0)
            variable = tk.StringVar(self)
            self._variables[cle] = variable
            ttk.Label(self, text=libelle, style="Champ.TLabel").grid(
                row=2 * ligne, column=colonne, sticky="w", padx=marge
            )
            entree = ttk.Entry(
                self, textvariable=variable, width=largeur, font=(POLICE, 10),
                show="•" if cle in secrets else "",
            )
            entree.grid(
                row=2 * ligne + 1, column=colonne, sticky="ew", padx=marge, pady=(2, 10)
            )
            self.columnconfigure(colonne, weight=1)
            self._entrees.append(entree)

    def valider_avec_entree(self, action: Callable[[], None]) -> None:
        """Associe la touche Entrée à une action."""
        for entree in self._entrees:
            entree.bind("<Return>", lambda _evenement: action())

    def placer_curseur(self) -> None:
        """Place le curseur dans le premier champ."""
        self._entrees[0].focus_set()

    def valeurs(self) -> dict[str, str]:
        """Valeurs saisies."""
        return {cle: v.get() for cle, v in self._variables.items()}

    def remplir(self, valeurs: dict[str, str]) -> None:
        """Remplit le composant."""
        for cle, variable in self._variables.items():
            variable.set(valeurs.get(cle, ""))

    def vider(self) -> None:
        """Efface les champs."""
        self.remplir({})


class Liste(ttk.Combobox):
    """Liste déroulante associant une clé à chaque libellé."""

    def __init__(self, parent: tk.Misc, largeur: int = 40) -> None:
        super().__init__(parent, state="readonly", width=largeur, font=(POLICE, 10))
        self._cles: list[str] = []

    def definir(self, choix: dict[str, str]) -> None:
        """Remplace les choix."""
        precedente = self.cle()
        self._cles = list(choix)
        self["values"] = list(choix.values())
        if self._cles:
            self.current(self._cles.index(precedente) if precedente in self._cles else 0)
        else:
            self.set("")

    def cle(self) -> str:
        """Clé du choix sélectionné."""
        index = self.current()
        return self._cles[index] if 0 <= index < len(self._cles) else ""


class Defilement(ttk.Scrollbar):
    """Barre de défilement visible seulement quand le contenu dépasse."""

    def set(self, first: float | str, last: float | str) -> None:
        """Appelée par le tableau avec la partie visible, de 0 à 1."""
        super().set(first, last)
        if float(first) <= 0 and float(last) >= 1:
            self.grid_remove()
        else:
            self.grid()


class Tableau(ttk.Frame):
    """Tableau à lignes alternées ; chaque ligne porte un identifiant."""

    def __init__(
        self,
        parent: tk.Misc,
        colonnes: dict[str, int],
        hauteur: int = 5,
        vide: str = "Aucun élément à afficher.",
    ) -> None:
        super().__init__(parent, style="Blanc.TFrame")
        self._arbre = ttk.Treeview(
            self, columns=list(colonnes), show="headings", height=hauteur, selectmode="browse"
        )
        for nom, largeur in colonnes.items():
            taille = round(largeur * echelle(self))
            self._arbre.column(nom, width=taille, minwidth=taille, anchor="w")
            self._arbre.heading(nom, text=nom, anchor="w")
            if nom in COLONNES_A_DROITE:
                self._arbre.column(nom, anchor="e")
                self._arbre.heading(nom, text=nom + MARGE_DROITE, anchor="e")
        self._a_droite = [nom in COLONNES_A_DROITE for nom in colonnes]
        self._arbre.tag_configure("paire", background="#f5f8fb")
        for statut, couleur in COULEURS_STATUTS.items():
            self._arbre.tag_configure(statut, foreground=couleur)
        vertical = Defilement(self, orient="vertical", command=self._arbre.yview)
        horizontal = Defilement(self, orient="horizontal", command=self._arbre.xview)
        self._arbre.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        # Place réservée : une barre qui apparaît ne doit pas changer la taille du tableau.
        self.rowconfigure(1, minsize=RESERVE_DEFILEMENT)
        self.columnconfigure(1, minsize=RESERVE_DEFILEMENT)
        self._arbre.grid(row=0, column=0, sticky="nsew")
        vertical.grid(row=0, column=1, sticky="ns", padx=(4, 0))
        horizontal.grid(row=1, column=0, sticky="ew", pady=(4, 0))
        self._vide = ttk.Label(self, text=vide, style="CarteAide.TLabel")

    def remplir(self, lignes: list[tuple[int, tuple[str, ...]]]) -> None:
        """Remplit le composant."""
        precedente = self._arbre.selection()
        self._arbre.delete(*self._arbre.get_children())
        for rang, (identifiant, valeurs) in enumerate(lignes):
            marques = [v for v in valeurs if v in COULEURS_STATUTS]
            if rang % 2:
                marques.append("paire")
            cellules = [
                valeur + MARGE_DROITE if a_droite else valeur
                for valeur, a_droite in zip(valeurs, self._a_droite, strict=True)
            ]
            self._arbre.insert("", "end", iid=str(identifiant), values=cellules, tags=marques)
        conservee = [i for i in precedente if self._arbre.exists(i)]
        if conservee:
            self._arbre.selection_set(conservee)
        if lignes:
            self._vide.place_forget()
        else:
            self._vide.place(relx=0.5, rely=0.6, anchor="center")

    def selection(self) -> int | None:
        """Identifiant de la ligne sélectionnée."""
        choisies = self._arbre.selection()
        return int(choisies[0]) if choisies else None

    def selectionner(self, identifiant: int) -> None:
        """Sélectionne une ligne."""
        self._arbre.selection_set(str(identifiant))


def barre_boutons(
    parent: tk.Misc,
    boutons: dict[str, Callable[[], None]],
    principal: str = "",
    danger: str = "",
) -> ttk.Frame:
    """Crée une rangée de boutons ; l'action principale est pleine, la dangereuse est rouge."""
    cadre = ttk.Frame(parent, style="Blanc.TFrame")
    for texte, action in boutons.items():
        style = {principal: "TButton", danger: "Danger.TButton"}.get(texte, "Discret.TButton")
        ttk.Button(cadre, text=texte, command=action, style=style).pack(
            side="left", padx=(0, 8)
        )
    return cadre
