from datetime import date

from flask import Blueprint, render_template, request

import articles
import stock

bp = Blueprint("stock", __name__, url_prefix="/stock")


@bp.get("")
def page():
    jour = request.args.get("date") or date.today().isoformat()
    q = request.args.get("q", "").lower()
    categorie = request.args.get("categorie", "")
    par_reference = {l[0]: l[2] for l in articles.lister()}
    lignes = [
        (ref, nom, par_reference.get(ref, ""), quantite)
        for ref, nom, quantite in stock.stock_a_date(jour)
        if (q in ref.lower() or q in nom.lower())
        and categorie in ("", par_reference.get(ref))
    ]
    return render_template("stock.html", jour=jour, lignes=lignes, q=q,
                           categorie=categorie,
                           categories=sorted(set(par_reference.values())))