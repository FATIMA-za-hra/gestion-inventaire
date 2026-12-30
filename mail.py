"""Envoi des alertes par e-mail avec SMTP."""
import json
import os
import smtplib
import ssl
from email.message import EmailMessage

import alertes

CONFIG_MAIL = "mail_config.json"
BROUILLON = "messages/recapitulatif.txt"
ORDRE = {"RUPTURE": 0, "URGENT": 1, "A_COMMANDER": 2}


def signature(alerte):
    """Change si le statut ou la quantité change."""
    return f"{alerte['statut']}|{alerte['quantite']}"


def rediger(nouvelles):
    lignes = [f"- {a['reference']} {a['designation']} : stock {a['stock']}, seuil {a['seuil']}, "
              f"commander {a['quantite']} ({a['statut']})" for a in nouvelles]
    return ("Bonjour,\n\nLes articles suivants sont à réapprovisionner "
            f"(situation au {nouvelles[0]['date']}) :\n\n" + "\n".join(lignes)
            + "\n\nCordialement,\nGestion des stocks\n")


def charger_config():
    with open(CONFIG_MAIL, encoding="utf-8") as f:
        config = json.load(f)
    for cle in ("serveur", "port", "expediteur", "mot_de_passe", "destinataire"):
        if not config.get(cle):
            raise ValueError(f"paramètre manquant : {cle}")
    return config


def envoyer(sujet, texte, config):
    message = EmailMessage()
    message["Subject"] = sujet
    message["From"] = config["expediteur"]
    message["To"] = config["destinataire"]
    message.set_content(texte)
    with smtplib.SMTP(config["serveur"], config["port"], timeout=15) as serveur:
        serveur.starttls(context=ssl.create_default_context())
        serveur.login(config["expediteur"], config["mot_de_passe"].replace(" ", ""))
        serveur.send_message(message)


def envoyer_nouvelles():
    """Envoie un seul e-mail avec les alertes nouvelles ou modifiées. Retourne un compte rendu."""
    journal = alertes.charger_journal()
    nouvelles = [a for a in journal.values()
                 if a["etat"] == "OUVERTE" and a.get("envoyee") != signature(a)]
    if not nouvelles:
        return "Aucune nouvelle alerte à envoyer par e-mail"
    nouvelles.sort(key=lambda a: ORDRE.get(a["statut"], 3))
    sujet = f"{len(nouvelles)} article(s) à réapprovisionner"
    texte = rediger(nouvelles)

    os.makedirs("messages", exist_ok=True)
    with open(BROUILLON, "w", encoding="utf-8") as f:
        f.write(f"Objet : {sujet}\n\n{texte}")

    try:
        envoyer(sujet, texte, charger_config())
    except FileNotFoundError:
        return f"E-mail non envoyé : mail_config.json absent. Message prêt dans {BROUILLON}"
    except ValueError as erreur:
        return f"E-mail non envoyé : mail_config.json invalide ({erreur})"
    except OSError as erreur:
        return f"E-mail non envoyé : {erreur}. Message prêt dans {BROUILLON}"

    for alerte in nouvelles:
        alerte["envoyee"] = signature(alerte)
    with open(alertes.JOURNAL, "w", encoding="utf-8") as f:
        json.dump(journal, f, ensure_ascii=False, indent=2)
    return f"E-mail envoyé ({len(nouvelles)} article(s))"