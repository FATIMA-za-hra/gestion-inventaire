"""Rapports, statistiques et graphiques."""
import os
import db
from collections import Counter

import matplotlib.pyplot as plt


def afficher_tableau(resultats):
    print(f"{'Réf.':<8}{'Stock':>6}{'Conso/j':>9}{'Seuil':>8}{'Qté':>6}  Statut")
    for r in resultats:
        print(f"{r['reference']:<8}{r['stock']:>6}{r['consommation']:>9}{r['seuil']:>8}"
              f"{r['quantite']:>6}  {r['statut']}")


def generer_rapport(resultats, config):
    os.makedirs("exports", exist_ok=True)
    statuts = Counter(r["statut"] for r in resultats)
    lignes = [f"Rapport de stock au {config['date_reference']}",
              f"Période analysée : {config['periode_debut']} au {config['periode_fin']}",
              f"Nombre d'articles : {len(resultats)}", ""]
    lignes += [f"{statut} : {nombre}" for statut, nombre in sorted(statuts.items())]
    lignes += ["", "Articles les plus consommés (unités par jour) :"]
    top = sorted(resultats, key=lambda r: r["consommation"], reverse=True)[:5]
    lignes += [f"- {r['reference']} {r['designation']} : {r['consommation']}" for r in top]
    texte = "\n".join(lignes)
    if db.actif():
        db.enregistrer_previsions(resultats, config)
    with open("exports/rapport.txt", "w", encoding="utf-8") as f:
        f.write(texte)
    return texte


def graphique_stock_seuil(resultats):
    refs = [r["reference"] for r in resultats]
    x = range(len(refs))
    plt.figure(figsize=(12, 5))
    plt.bar([i - 0.2 for i in x], [r["stock"] for r in resultats], 0.4, label="Stock")
    plt.bar([i + 0.2 for i in x], [r["seuil"] for r in resultats], 0.4, label="Seuil")
    plt.xticks(x, refs, rotation=90)
    plt.title("Stock actuel et seuil par article")
    plt.ylabel("Unités")
    plt.legend()
    plt.tight_layout()
    plt.show()


def graphique_evolution(mouvements, reference, calculer_stock):
    dates = sorted({m["date"] for m in mouvements if m["reference"] == reference})
    if not dates:
        print("Aucun résultat")
        return
    valeurs = [calculer_stock(mouvements, reference, jour) for jour in dates]
    plt.figure(figsize=(10, 4))
    plt.step(dates, valeurs, where="post", marker="o")
    plt.xticks(rotation=45)
    plt.title(f"Évolution du stock de {reference}")
    plt.xlabel("Date")
    plt.ylabel("Unités")
    plt.tight_layout()
    plt.show()


def graphique_delais(scenario1, scenario2, delai1, delai2):
    paires = [(a, b) for a, b in zip(scenario1, scenario2) if a["quantite"] or b["quantite"]]
    if not paires:
        print("Aucun achat à comparer")
        return
    x = range(len(paires))
    plt.figure(figsize=(10, 4))
    plt.bar([i - 0.2 for i in x], [a["quantite"] for a, _ in paires], 0.4, label=f"{delai1} jours")
    plt.bar([i + 0.2 for i in x], [b["quantite"] for _, b in paires], 0.4, label=f"{delai2} jours")
    plt.xticks(x, [a["reference"] for a, _ in paires])
    plt.title("Quantités à commander selon le délai fournisseur")
    plt.ylabel("Unités")
    plt.legend()
    plt.tight_layout()
    plt.show()