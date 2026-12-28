"""Chargement des données et calculs communs à la console et au web."""
import json

import fournisseurs
import prevision


def stock_a_date(mouvements, reference, jour):
    """PROVISOIRE : à remplacer par la fonction du binôme dans calcul.py."""
    par_id = {m["id"]: m for m in mouvements}
    stock = 0
    for m in mouvements:
        if m["reference"] != reference or m["date"] > jour:
            continue
        if m["type"] == "ANNULATION":
            origine = par_id[m["id_annule"]]
            q = int(origine["quantite"])
            stock += -q if origine["type"] == "ENTREE" else q
        else:
            q = int(m["quantite"])
            stock += q if m["type"] == "ENTREE" else -q
    return stock


def charger():
    """Retourne toutes les données et les résultats de l'analyse."""
    try:
        with open("config.json", encoding="utf-8") as f:
            config = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        raise SystemExit("config.json absent ou invalide")
    liste, rejets = fournisseurs.charger()
    articles = fournisseurs.appliquer_delais(fournisseurs.lire_csv("data/articles.csv"), liste)
    mouvements = fournisseurs.lire_csv("data/mouvements.csv")
    stocks = {a["reference"]: stock_a_date(mouvements, a["reference"], config["date_reference"])
              for a in articles}
    resultats = prevision.analyser(articles, mouvements, stocks, config)
    return {"config": config, "fournisseurs": liste, "rejets": rejets, "articles": articles,
            "mouvements": mouvements, "stocks": stocks, "resultats": resultats,
            "achats": prevision.achats_proposes(resultats)}