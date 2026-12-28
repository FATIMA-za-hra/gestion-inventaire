"""Gestion des fournisseurs."""
import csv
import db 

FICHIER = "data/fournisseurs.csv"
FICHIER_LIENS = "data/article_fournisseur.csv"
CHAMPS = ["id_fournisseur", "nom", "telephone", "email", "adresse", "delai_livraison_jours"]


def lire_csv(chemin):
    if db.actif():
        return db.lire(chemin)
    try:
        with open(chemin, newline="", encoding="utf-8-sig") as f:
            lignes = list(csv.DictReader(f))
    except FileNotFoundError:
        print(f"Fichier absent : {chemin}")
        return []
    if not lignes:
        print(f"Aucune donnée dans {chemin}")
    return lignes


def valider(ligne, ids):
    if not ligne["id_fournisseur"].isdecimal():
        return "identifiant invalide"
    """Retourne le motif de rejet, ou None si la ligne est valide."""
    if any(not (ligne.get(champ) or "").strip() for champ in ("id_fournisseur", "nom", "delai_livraison_jours")):
        return "valeur manquante"
    if ligne["id_fournisseur"] in ids:
        return "identifiant en double"
    if not ligne["delai_livraison_jours"].isdecimal():
        return "délai invalide"
    if ligne.get("email") and "@" not in ligne["email"]:
        return "email invalide"
    return None


def charger():
    fournisseurs, rejets = {}, []
    for numero, ligne in enumerate(lire_csv(FICHIER), start=2):
        motif = valider(ligne, fournisseurs)
        if motif:
            rejets.append((numero, motif))
        else:
            fournisseurs[ligne["id_fournisseur"]] = ligne
    return fournisseurs, rejets


def sauvegarder(fournisseurs):
    if db.actif():
        db.sauvegarder_fournisseurs(fournisseurs)
        return
    with open(FICHIER, "w", newline="", encoding="utf-8") as f:
        ecrivain = csv.DictWriter(f, fieldnames=CHAMPS, extrasaction="ignore")
        ecrivain.writeheader()
        ecrivain.writerows(fournisseurs.values())


def ajouter(fournisseurs, nouveau):
    motif = valider(nouveau, fournisseurs)
    if motif:
        return False, motif
    fournisseurs[nouveau["id_fournisseur"]] = nouveau
    sauvegarder(fournisseurs)
    return True, "Fournisseur ajouté"


def modifier_delai(fournisseurs, identifiant, delai):
    if identifiant not in fournisseurs:
        return False, "Fournisseur inconnu"
    if not delai.isdecimal():
        return False, "Délai invalide"
    fournisseurs[identifiant]["delai_livraison_jours"] = delai
    sauvegarder(fournisseurs)
    return True, "Délai modifié"


def fournisseurs_principaux():
    """Retourne {reference: id_fournisseur}."""
    return {l["reference"]: l["id_fournisseur"] for l in lire_csv(FICHIER_LIENS) if l["principal"] == "1"}


def afficher(fournisseurs):
    if not fournisseurs:
        print("Aucun résultat")
    for f in fournisseurs.values():
        print(f"{f['id_fournisseur']} | {f['nom']} | {f['email']} | {f['delai_livraison_jours']} jours")




def appliquer_delais(articles, fournisseurs):
    """Donne à chaque article le délai actuel de son fournisseur principal."""
    principaux = fournisseurs_principaux()
    resultat = []
    for article in articles:
        fournisseur = fournisseurs.get(principaux.get(article["reference"]))
        if fournisseur:
            article = {**article, "delai_jours": fournisseur["delai_livraison_jours"]}
        resultat.append(article)
    return resultat



def prochain_id(fournisseurs):
    return str(max((int(i) for i in fournisseurs), default=0) + 1)


def modifier(fournisseurs, donnees):
    identifiant = donnees["id_fournisseur"]
    if identifiant not in fournisseurs:
        return False, "Fournisseur inconnu"
    motif = valider(donnees, [i for i in fournisseurs if i != identifiant])
    if motif:
        return False, motif
    fournisseurs[identifiant] = donnees
    sauvegarder(fournisseurs)
    return True, "Fournisseur modifié"


def supprimer(fournisseurs, identifiant, commandes):
    """Refuse la suppression si le fournisseur est encore utilisé."""
    if identifiant not in fournisseurs:
        return False, "Fournisseur inconnu"
    if identifiant in fournisseurs_principaux().values():
        return False, "Suppression refusée : fournisseur principal d'au moins un article"
    if any(c["id_fournisseur"] == identifiant for c in commandes):
        return False, "Suppression refusée : des commandes existent pour ce fournisseur"
    del fournisseurs[identifiant]
    if db.actif():
        db.supprimer_fournisseur(identifiant)
    else:
        sauvegarder(fournisseurs)
        liens = [l for l in lire_csv(FICHIER_LIENS) if l["id_fournisseur"] != identifiant]
        if liens:
            with open(FICHIER_LIENS, "w", newline="", encoding="utf-8") as f:
                ecrivain = csv.DictWriter(f, fieldnames=liens[0].keys())
                ecrivain.writeheader()
                ecrivain.writerows(liens)
    return True, "Fournisseur supprimé"