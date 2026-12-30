"""Gestion des alertes, sans doublon."""
import csv
import json
import os
import db

JOURNAL = "exports/alertes.json"
EXPORT = "exports/alertes.csv"
CHAMPS = ["reference", "designation", "statut", "stock", "seuil", "quantite", "delai", "date", "etat"]


def charger_journal():
    try:
        with open(JOURNAL, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}
    except json.JSONDecodeError:
        print("Journal des alertes illisible : il sera recréé")
        return {}


def rediger_message(alerte, destinataire):
    return (f"À : {destinataire}\n"
            f"Objet : Réapprovisionnement {alerte['reference']} - {alerte['statut']}\n\n"
            "Bonjour,\n\n"
            f"L'article {alerte['designation']} ({alerte['reference']}) a un stock de "
            f"{alerte['stock']} unité(s) au {alerte['date']}.\n"
            f"Seuil de réapprovisionnement : {alerte['seuil']}.\n"
            f"Quantité proposée : {alerte['quantite']} (délai : {alerte['delai']} jours).\n\n"
            "Cordialement,\nGestion des stocks\n")


def mettre_a_jour(achats, config):
    """Une seule alerte par référence. Elle est clôturée si le besoin disparaît."""
    os.makedirs("exports", exist_ok=True)
    os.makedirs("messages", exist_ok=True)
    journal = charger_journal()
    actives = set()
    for achat in achats:
        ref = achat["reference"]
        actives.add(ref)
        alerte = {champ: achat.get(champ) for champ in CHAMPS}
        alerte["date"] = config["date_reference"]
        alerte["etat"] = "OUVERTE"
        ancienne = journal.get(ref, {})
        if ancienne.get("etat") == "OUVERTE" and "envoyee" in ancienne:
            alerte["envoyee"] = ancienne["envoyee"]
        journal[ref] = alerte
        with open(f"messages/{ref}.txt", "w", encoding="utf-8") as f:
            f.write(rediger_message(alerte, config["destinataire_alertes"]))
    for ref, alerte in journal.items():
        if ref not in actives:
            alerte["etat"] = "CLOTUREE"
            if os.path.exists(f"messages/{ref}.txt"):
                os.remove(f"messages/{ref}.txt")
    with open(JOURNAL, "w", encoding="utf-8") as f:
        json.dump(journal, f, ensure_ascii=False, indent=2)
    if db.actif():
        db.synchroniser_alertes(journal)
    ouvertes = [journal[a["reference"]] for a in achats]
    with open(EXPORT, "w", newline="", encoding="utf-8-sig") as f:
        ecrivain = csv.DictWriter(f, fieldnames=CHAMPS, extrasaction="ignore")
        ecrivain.writeheader()
        ecrivain.writerows(ouvertes)
    return ouvertes