"""Graphiques Matplotlib convertis en images pour les pages web."""
import base64
from io import BytesIO

from matplotlib.figure import Figure

FONCE, MOYEN, CIEL, CLAIR = "#0b4a6f", "#0e7490", "#38bdf8", "#bae6fd"


def _image(figure):
    tampon = BytesIO()
    figure.tight_layout()
    figure.savefig(tampon, format="png", dpi=110)
    return base64.b64encode(tampon.getvalue()).decode()


def _axes(titre, taille=(11, 4)):
    figure = Figure(figsize=taille)
    axe = figure.subplots()
    axe.set_title(titre, color=FONCE, fontweight="bold", pad=12)
    axe.spines[["top", "right"]].set_visible(False)
    axe.grid(axis="y", color="#e0f2fe")
    axe.set_axisbelow(True)
    return figure, axe


def _barres(etiquettes, series, titre):
    figure, axe = _axes(titre)
    x = range(len(etiquettes))
    for decalage, couleur, (nom, valeurs) in zip((-0.2, 0.2), (FONCE, CIEL), series):
        axe.bar([i + decalage for i in x], valeurs, 0.4, label=nom, color=couleur)
    axe.set_xticks(list(x), etiquettes, rotation=90)
    axe.set_ylabel("Unités")
    axe.legend(frameon=False)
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
    figure, axe = _axes(f"Évolution du stock de {reference}")
    axe.step(dates, [calculer_stock(mouvements, reference, j) for j in dates],
             where="post", marker="o", color=MOYEN, linewidth=2)
    axe.tick_params(axis="x", rotation=45)
    axe.set_xlabel("Date")
    axe.set_ylabel("Unités")
    return _image(figure)


def courbe(dates, entrees, sorties):
    if not dates:
        return None
    figure, axe = _axes("Entrées et sorties")
    axe.plot(dates, entrees, marker="o", color=FONCE, linewidth=2, label="Entrées")
    axe.plot(dates, sorties, marker="o", color=CIEL, linewidth=2, label="Sorties")
    axe.tick_params(axis="x", rotation=45)
    axe.legend(frameon=False)
    return _image(figure)


def cercle(statuts):
    if not statuts:
        return None
    figure = Figure(figsize=(6, 4))
    axe = figure.subplots()
    axe.pie(list(statuts.values()), labels=list(statuts.keys()),
            colors=[FONCE, CIEL, CLAIR, MOYEN], autopct="%1.0f%%", startangle=90,
            pctdistance=0.8, wedgeprops={"width": 0.4, "edgecolor": "white"})
    axe.set_title("État du stock", color=FONCE, fontweight="bold")
    return _image(figure)


def histogramme(references, quantites):
    if not references:
        return None
    figure, axe = _axes("Articles les plus consommés")
    axe.bar(references, quantites, color=MOYEN)
    axe.set_ylabel("Consommation moyenne par jour")
    return _image(figure)