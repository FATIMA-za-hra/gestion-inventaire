from flask import Blueprint, redirect, render_template, request

import mouvements
from web_commun import executer, nombre

bp = Blueprint("mouvements", __name__, url_prefix="/mouvements")


@bp.get("")
def page():
    f = {nom: request.args.get(nom, "").strip()
         for nom in ("article", "type", "statut", "debut", "fin")}
    lignes = [
        l for l in mouvements.lister(100000)
        if f["article"].upper() in l[1].upper()
        and f["type"] in ("", l[2])
        and f["statut"] in ("", l[5])
        and (not f["debut"] or str(l[4]) >= f["debut"])
        and (not f["fin"] or str(l[4]) <= f["fin"])
    ]
    return render_template("mouvements.html", lignes=lignes, f=f)


@bp.post("/ajouter")
def ajouter():
    f = request.form
    fonction = mouvements.entree if f["type"] == "entree" else mouvements.sortie
    executer(lambda: fonction(f["reference"].strip(), nombre(f["quantite"], 0),
                              f["motif"]), "Mouvement enregistré.")
    return redirect("/mouvements")


@bp.post("/annuler")
def annuler():
    f = request.form
    executer(lambda: mouvements.annuler(int(f["id"]), f["motif"]), "Mouvement annulé.")
    return redirect("/mouvements")