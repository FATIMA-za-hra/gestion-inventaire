"""Import d'articles depuis un fichier CSV (tout ou rien)."""
import csv
import io
from decimal import Decimal, InvalidOperation

from sauvegarde import connecter

COLONNES = ["reference", "nom", "categorie", "description",
            "stock_initial", "stock_securite", "prix_unitaire"]
TAILLES = {"reference": 30, "nom": 120, "categorie": 80}


def modele():
    """Fichier vide avec les titres des colonnes, lisible par Excel."""
    return ("\ufeff" + ";".join(COLONNES) + "\r\n").encode("utf-8")


def _texte(contenu):
    if contenu.startswith(b"PK"):
        raise ValueError("Fichier Excel détecté : enregistrez-le au format CSV.")
    try:
        return contenu.decode("utf-8-sig")
    except UnicodeDecodeError:
        return contenu.decode("cp1252")  # CSV classique d'Excel


def _nombre(valeur, colonne, ligne, defaut):
    valeur = valeur.replace(" ", "").replace("\xa0", "").replace("\u202f", "")
    if not valeur:
        return defaut
    try:
        n = Decimal(valeur.replace(",", "."))
    except InvalidOperation:
        raise ValueError(f"Ligne {ligne} : {colonne} n'est pas un nombre.")
    if not n.is_finite() or n < 0 or n >= Decimal("9999999999"):
        raise ValueError(f"Ligne {ligne} : {colonne} est négatif ou trop grand.")
    return n


def lire(contenu):
    """Vérifie le fichier et renvoie la liste des articles à ajouter."""
    texte = _texte(contenu)
    premiere = texte.split("\n", 1)[0]
    separateur = ";" if ";" in premiere else ","
    lecteur = csv.reader(io.StringIO(texte, newline=""), delimiter=separateur)
    titres = [t.strip().lower() for t in next(lecteur, [])]
    manquantes = [c for c in COLONNES if c not in titres]
    if manquantes:
        raise ValueError("Colonnes manquantes : " + ", ".join(manquantes))

    articles = []
    for numero, valeurs in enumerate(lecteur, start=2):
        if not any(v.strip() for v in valeurs):
            continue  # ligne vide
        a = {t: v.strip() for t, v in zip(titres, valeurs)}
        for colonne, taille in TAILLES.items():
            if not a.get(colonne):
                raise ValueError(f"Ligne {numero} : {colonne} est obligatoire.")
            if len(a[colonne]) > taille:
                raise ValueError(f"Ligne {numero} : {colonne} dépasse {taille} caractères.")
        articles.append((numero, (
            a["reference"], a["nom"], a["categorie"], a.get("description") or None,
            _nombre(a.get("stock_initial", ""), "stock_initial", numero, 0),
            _nombre(a.get("stock_securite", ""), "stock_securite", numero, 0),
            _nombre(a.get("prix_unitaire", ""), "prix_unitaire", numero, None),
        )))
    if not articles:
        raise ValueError("Le fichier ne contient aucun article.")
    return articles


def importer(contenu):
    """Ajoute tous les articles, ou aucun s'il y a une erreur."""
    articles = lire(contenu)
    with connecter() as conn:
        for numero, valeurs in articles:
            resultat = conn.execute(
                """
                INSERT INTO article (reference, nom, categorie, description,
                                     stock_initial, stock_securite, prix_unitaire)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (reference) DO NOTHING
                """,
                valeurs,
            )
            if resultat.rowcount == 0:
                raise ValueError(f"Ligne {numero} : la référence {valeurs[0]} existe déjà.")
    return len(articles)