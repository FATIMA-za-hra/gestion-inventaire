from flask import Blueprint, redirect, render_template, request

import categories
from web_commun import executer

bp = Blueprint("categories", __name__, url_prefix="/categories")


@bp.get("")
def page():
    q = request.args.get("q", "")
    lignes = [l for l in categories.lister() if q.lower() in l[0].lower()]
    return render_template("categories.html", lignes=lignes, q=q)


@bp.post("/renommer")
def renommer():
    f = request.form
    executer(lambda: categories.renommer(f["ancien"], f["nouveau"]), "Catégorie renommée.")
    return redirect("/categories")