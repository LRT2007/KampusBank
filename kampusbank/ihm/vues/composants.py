"""Composants graphiques réutilisables."""

import tkinter as tk
from collections.abc import Callable, Sequence
from tkinter import messagebox, ttk

BLEU = "#14365c"
FOND = "#f4f6f9"


def appliquer_style(racine: tk.Misc) -> None:
    """Définit le thème graphique."""
    style = ttk.Style(racine)
    style.theme_use("clam")
    style.configure(".", background=FOND, font=("Segoe UI", 10))
    style.configure("Titre.TLabel", font=("Segoe UI", 18, "bold"), foreground=BLEU)
    style.configure("TButton", padding=(12, 5), background=BLEU, foreground="white")
    style.map("TButton", background=[("active", "#215a96")])
    style.configure("Treeview", background="white", fieldbackground="white", rowheight=26)
    style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))
    style.configure("TNotebook.Tab", padding=(14, 6))


class Vue(ttk.Frame):
    """Cadre de base capable d'afficher des messages."""

    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent, padding=12)

    def afficher_erreur(self, message: str) -> None:
        """Affiche un message d'erreur."""
        messagebox.showerror("Erreur", message, parent=self)

    def afficher_info(self, message: str) -> None:
        """Affiche une information."""
        messagebox.showinfo("KampusBank", message, parent=self)

    def confirmer(self, question: str) -> bool:
        """Demande une confirmation."""
        return messagebox.askyesno("Confirmation", question, parent=self)


class Formulaire(ttk.Frame):
    """Liste de champs « libellé : saisie »."""

    def __init__(
        self,
        parent: tk.Misc,
        champs: dict[str, str],
        secrets: Sequence[str] = (),
    ) -> None:
        super().__init__(parent)
        self._variables: dict[str, tk.StringVar] = {}
        for ligne, (cle, libelle) in enumerate(champs.items()):
            variable = tk.StringVar(self)
            self._variables[cle] = variable
            ttk.Label(self, text=libelle).grid(row=ligne, column=0, sticky="w", pady=3, padx=6)
            ttk.Entry(
                self, textvariable=variable, width=38, show="•" if cle in secrets else ""
            ).grid(row=ligne, column=1, sticky="ew", pady=3, padx=6)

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
        super().__init__(parent, state="readonly", width=largeur)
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


class Tableau(ttk.Frame):
    """Tableau avec barre de défilement ; chaque ligne porte un identifiant."""

    def __init__(self, parent: tk.Misc, colonnes: dict[str, int], hauteur: int = 8) -> None:
        super().__init__(parent)
        self._arbre = ttk.Treeview(
            self, columns=list(colonnes), show="headings", height=hauteur, selectmode="browse"
        )
        for nom, largeur in colonnes.items():
            self._arbre.heading(nom, text=nom)
            self._arbre.column(nom, width=largeur, minwidth=largeur, anchor="w")
        barre = ttk.Scrollbar(self, orient="vertical", command=self._arbre.yview)
        defilement = ttk.Scrollbar(self, orient="horizontal", command=self._arbre.xview)
        self._arbre.configure(yscrollcommand=barre.set, xscrollcommand=defilement.set)
        defilement.pack(side="bottom", fill="x")
        self._arbre.pack(side="left", fill="both", expand=True)
        barre.pack(side="right", fill="y")

    def remplir(self, lignes: list[tuple[int, tuple[str, ...]]]) -> None:
        """Remplit le composant."""
        precedente = self._arbre.selection()
        self._arbre.delete(*self._arbre.get_children())
        for identifiant, valeurs in lignes:
            self._arbre.insert("", "end", iid=str(identifiant), values=valeurs)
        conservee = [i for i in precedente if self._arbre.exists(i)]
        if conservee:
            self._arbre.selection_set(conservee)

    def selection(self) -> int | None:
        """Identifiant de la ligne sélectionnée."""
        choisies = self._arbre.selection()
        return int(choisies[0]) if choisies else None


def barre_boutons(parent: tk.Misc, boutons: dict[str, Callable[[], None]]) -> ttk.Frame:
    """Crée une rangée de boutons."""
    cadre = ttk.Frame(parent)
    for texte, action in boutons.items():
        ttk.Button(cadre, text=texte, command=action).pack(side="left", padx=(0, 8))
    return cadre
