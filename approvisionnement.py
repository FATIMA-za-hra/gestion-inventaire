"""Gestion des approvisionnements."""
import csv
import os
import db

FICHIER = "exports/approvisionnements.csv"
CHAMPS = ["id", "date", "reference", "id_fournisseur", "quantite", "statut"]
TRANSITIONS = {
    "PROPOSE": ["VALIDE", "ANNULE"],
    "VALIDE": ["COMMANDE", "ANNULE"],
    "COMMANDE": ["RECU", "ANNULE"],
    "RECU": [],
    "ANNULE": [],
}


def charger():
    if db.actif():
        return db.lire_commandes()
    if not os.path.exists(FICHIER):
        return []
    with open(FICHIER, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def sauvegarder(commandes):
    if db.actif():
        db.sauvegarder_commandes(commandes)
        return
    os.makedirs("exports", exist_ok=True)
    with open(FICHIER, "w", newline="", encoding="utf-8") as f:
        ecrivain = csv.DictWriter(f, fieldnames=CHAMPS)
        ecrivain.writeheader()
        ecrivain.writerows(commandes)


def proposer(achats, principaux, date_reference):
    """Crée ou met à jour les propositions, sans doublon."""
    commandes = charger()
    for achat in achats:
        ref = achat["reference"]
        en_cours = next((c for c in commandes if c["reference"] == ref
                         and c["statut"] in ("PROPOSE", "VALIDE", "COMMANDE")), None)
        if en_cours is None:
            commandes.append({"id": str(len(commandes) + 1), "date": date_reference,
                              "reference": ref, "id_fournisseur": principaux.get(ref, ""),
                              "quantite": achat["quantite"], "statut": "PROPOSE"})
        elif en_cours["statut"] == "PROPOSE":
            en_cours["quantite"] = achat["quantite"]
            en_cours["date"] = date_reference
    sauvegarder(commandes)
    return commandes


def changer_statut(identifiant, nouveau):
    commandes = charger()
    for commande in commandes:
        if commande["id"] == identifiant:
            if nouveau not in TRANSITIONS.get(commande["statut"], []):
                return False, f"Passage de {commande['statut']} à {nouveau} interdit"
            commande["statut"] = nouveau
            sauvegarder(commandes)
            return True, "Statut modifié"
    return False, "Commande introuvable"


def afficher(commandes):
    if not commandes:
        print("Aucun résultat")
    for c in commandes:
        print(f"{c['id']} | {c['reference']} | fournisseur {c['id_fournisseur']} | "
              f"{c['quantite']} | {c['statut']}")