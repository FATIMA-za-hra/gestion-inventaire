"""Lancer : python app.py  puis ouvrir http://localhost:5000"""
import auth
from collections import Counter

from flask import Flask, flash, redirect, render_template, request, url_for

import alertes
import approvisionnement
import fournisseurs
import graphiques_web
import prevision
import rapports
import services
import web_articles
import web_categories
import web_mouvements
import web_stock

app = Flask(__name__)
app.secret_key = auth.cle_secrete()
app.register_blueprint(auth.bp)

for module in (web_articles, web_categories, web_mouvements, web_stock):
    app.register_blueprint(module.bp)


@app.route("/")
def index():
    d = services.charger()
    d1, d2 = d["config"]["delais_simules_jours"]
    s1, s2 = (prevision.analyser(d["articles"], d["mouvements"], d["stocks"], d["config"], x)
              for x in (d1, d2))
    return render_template("index.html",
                           statuts=Counter(r["statut"] for r in d["resultats"]),
                           graphique_stock=graphiques_web.stock_seuil(d["resultats"]),
                           graphique_delais=graphiques_web.delais(s1, s2, d1, d2))


@app.route("/analyse")
def analyse():
    d = services.charger()
    reference = request.args.get("reference", "").strip().upper()
    graphique = None
    if reference:
        graphique = graphiques_web.evolution(d["mouvements"], reference, services.stock_a_date)
        if graphique is None:
            flash("Aucun résultat pour cette référence")
    return render_template("analyse.html", resultats=d["resultats"], graphique=graphique)


@app.route("/fournisseurs", methods=["GET", "POST"])
def page_fournisseurs():
    liste = services.charger()["fournisseurs"]
    if request.method == "POST":
        action = request.form["action"]
        if action == "supprimer":
            resultat = fournisseurs.supprimer(liste, request.form["id_fournisseur"], approvisionnement.charger())
        else:
            donnees = {c: request.form.get(c, "").strip() for c in fournisseurs.CHAMPS}
            if action == "ajouter":
                donnees["id_fournisseur"] = fournisseurs.prochain_id(liste)
                resultat = fournisseurs.ajouter(liste, donnees)
            else:
                resultat = fournisseurs.modifier(liste, donnees)
        flash(resultat[1])
        return redirect(url_for("page_fournisseurs"))
    return render_template("fournisseurs.html", fournisseurs=liste.values())


@app.route("/alertes", methods=["GET", "POST"])
def page_alertes():
    d = services.charger()
    if request.method == "POST":
        alertes.mettre_a_jour(d["achats"], d["config"])
        flash("Alertes et messages générés")
        return redirect(url_for("page_alertes"))
    return render_template("alertes.html", alertes=alertes.charger_journal().values())


@app.route("/approvisionnements", methods=["GET", "POST"])
def page_approvisionnements():
    if request.method == "POST":
        if request.form["action"] == "proposer":
            d = services.charger()
            approvisionnement.proposer(d["achats"], fournisseurs.fournisseurs_principaux(),
                                       d["config"]["date_reference"])
            flash("Propositions mises à jour")
        else:
            flash(approvisionnement.changer_statut(request.form["id"], request.form["statut"])[1])
        return redirect(url_for("page_approvisionnements"))
    return render_template("approvisionnements.html", commandes=approvisionnement.charger(),
                           transitions=approvisionnement.TRANSITIONS)


@app.route("/rapport")
def rapport():
    d = services.charger()
    rapports.generer_rapport(d["resultats"], d["config"])
    top = sorted(d["resultats"], key=lambda r: r["consommation"], reverse=True)[:5]
    return render_template("rapport.html", config=d["config"], total=len(d["resultats"]),
                           statuts=Counter(r["statut"] for r in d["resultats"]),
                           achats=d["achats"], top=top,
                           unites=sum(a["quantite"] for a in d["achats"]))


if __name__ == "__main__":
    app.run(port=5000, debug=True)