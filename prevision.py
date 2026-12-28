"""Analyse prédictive de la consommation et quantités à commander."""
from datetime import date

from sympy import Integer, Rational, ceiling, symbols

d, L, H, SS, S = symbols("d L H SS S")
FORMULE_SEUIL = d * L + SS
FORMULE_QUANTITE = d * (L + H) + SS - S


def consommation_journaliere(mouvements, reference, debut, fin, date_reference):
    """Sorties non annulées de la période divisées par le nombre de jours."""
    nb_jours = (date.fromisoformat(fin) - date.fromisoformat(debut)).days + 1
    if nb_jours <= 0:
        raise ValueError("Période invalide : la fin précède le début")
    annules = {m["id_annule"] for m in mouvements
               if m["type"] == "ANNULATION" and m["date"] <= date_reference}
    total = sum(int(m["quantite"]) for m in mouvements
                if m["reference"] == reference and m["type"] == "SORTIE"
                and debut <= m["date"] <= fin and m["id"] not in annules)
    return Rational(total, nb_jours)


def calculer_seuil(conso, delai, securite):
    return FORMULE_SEUIL.subs({d: conso, L: delai, SS: securite})


def calculer_quantite(conso, delai, horizon, securite, stock):
    valeur = FORMULE_QUANTITE.subs({d: conso, L: delai, H: horizon, SS: securite, S: stock})
    return max(0, int(ceiling(valeur)))


def determiner_statut(a_historique, stock, conso, delai, seuil):
    if not a_historique:
        return "SANS_HISTORIQUE"
    if stock == 0:
        return "RUPTURE"
    if conso > 0 and Integer(stock) / conso < delai:
        return "URGENT"
    if stock <= seuil:
        return "A_COMMANDER"
    if conso == 0:
        return "SANS_CONSOMMATION"
    return "OK"


def analyser(articles, mouvements, stocks, config, delai_simule=None):
    """Retourne une ligne de résultat par article."""
    resultats = []
    reference_date = config["date_reference"]
    for article in articles:
        ref = article["reference"]
        stock = stocks[ref]
        securite = int(article["stock_securite"])
        delai = int(article["delai_jours"]) if delai_simule is None else delai_simule
        conso = consommation_journaliere(mouvements, ref, config["periode_debut"],
                                         config["periode_fin"], reference_date)
        historique = any(m["reference"] == ref and m["date"] <= reference_date for m in mouvements)
        seuil = calculer_seuil(conso, delai, securite)
        statut = determiner_statut(historique, stock, conso, delai, seuil)
        quantite = 0
        if statut in ("RUPTURE", "URGENT", "A_COMMANDER"):
            quantite = calculer_quantite(conso, delai, config["horizon_couverture_jours"], securite, stock)
        resultats.append({
            "reference": ref, "designation": article["designation"], "stock": stock,
            "consommation": round(float(conso), 2), "delai": delai,
            "seuil": round(float(seuil), 2),
            "couverture": round(float(stock / conso), 1) if conso > 0 else None,
            "statut": statut, "quantite": quantite,
        })
    return resultats


def achats_proposes(resultats):
    """Achats classés du plus urgent au moins urgent."""
    ordre = {"RUPTURE": 0, "URGENT": 1, "A_COMMANDER": 2}
    achats = [r for r in resultats if r["quantite"] > 0]
    return sorted(achats, key=lambda r: (ordre[r["statut"]],
                                         r["couverture"] if r["couverture"] is not None else float("inf")))