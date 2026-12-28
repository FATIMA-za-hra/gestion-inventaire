"""Graphiques Matplotlib convertis en images pour les pages web."""
import base64
from io import BytesIO

from matplotlib.figure import Figure


def _image(figure):
    tampon = BytesIO()
    figure.tight_layout()
    figure.savefig(tampon, format="png")
    return base64.b64encode(tampon.getvalue()).decode()


def _barres(etiquettes, series, titre):
    figure = Figure(figsize=(11, 4))
    axe = figure.subplots()
    x = range(len(etiquettes))
    for decalage, (nom, valeurs) in zip((-0.2, 0.2), series):
        axe.bar([i + decalage for i in x], valeurs, 0.4, label=nom)
    axe.set_xticks(list(x), etiquettes, rotation=90)
    axe.set_title(titre)
    axe.set_ylabel("Unités")
    axe.legend()
    return _image(figure)


def stock_seuil(resultats):
    return _barres([r["reference"] for r in resultats],
                   [("Stock", [r["stock"] for r in resultats]),
                    ("Seuil", [r["seuil"] for r in resultats])],
                   "Stock actuel et seuil par article")


def delais(scenario1, scenario2, delai1, delai2):
    paires = [(a, b) for a, b in zip(scenario1, scenario2) if a["quantite"] or b["quantite"]]
    if not paires:
        return None
    return _barres([a["reference"] for a, _ in paires],
                   [(f"{delai1} jours", [a["quantite"] for a, _ in paires]),
                    (f"{delai2} jours", [b["quantite"] for _, b in paires])],
                   "Quantités à commander selon le délai fournisseur")


def evolution(mouvements, reference, calculer_stock):
    dates = sorted({m["date"] for m in mouvements if m["reference"] == reference})
    if not dates:
        return None
    figure = Figure(figsize=(11, 4))
    axe = figure.subplots()
    axe.step(dates, [calculer_stock(mouvements, reference, j) for j in dates], where="post", marker="o")
    axe.tick_params(axis="x", rotation=45)
    axe.set_title(f"Évolution du stock de {reference}")
    axe.set_xlabel("Date")
    axe.set_ylabel("Unités")
    return _image(figure)