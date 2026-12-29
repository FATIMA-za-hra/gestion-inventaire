"""Permissions des utilisateurs et page d'administration."""
from flask import (Blueprint, flash, g, redirect, render_template, request,
                   session)

import auth
import db

PERMISSIONS = {
    "articles": "Articles et catégories",
    "stock": "Mouvements et stock",
    "achats": "Fournisseurs et approvisionnements",
    "analyse": "Alertes, analyse et rapports",
}

PAGES = {
    "/articles": "articles", "/categories": "articles",
    "/mouvements": "stock", "/stock": "stock",
    "/fournisseurs": "achats", "/approvisionnements": "achats",
    "/alertes": "analyse", "/analyse": "analyse", "/rapport": "analyse",
}

LIBRES = ("static", "auth.connexion", "auth.deconnexion")

DEPARTS = {"articles": "/articles", "stock": "/mouvements",
           "achats": "/fournisseurs"}

bp = Blueprint("permissions", __name__)


def _droits(identifiant):
    with db.connexion() as cnx:
        return cnx.execute(
            "SELECT role, permissions FROM utilisateur WHERE identifiant = %s",
            (identifiant,)).fetchone()


@bp.before_app_request
def verifier():
    g.role, g.droits = None, set()
    if request.endpoint == "static" or "utilisateur" not in session:
        return None  # auth.py redirige vers la connexion
    compte = _droits(session["utilisateur"])
    if compte is None:  # compte supprimé
        session.clear()
        return redirect("/connexion")
    g.role = compte["role"]
    g.droits = set(compte["permissions"].split(",")) - {""}
    if g.role == "admin":
        return None
    if request.endpoint == "index":  # accueil : aller dans son espace
        if "analyse" in g.droits:
            return None
        for permission, depart in DEPARTS.items():
            if permission in g.droits:
                return redirect(depart)
        flash("Aucune permission : contactez l'administrateur", "erreur")
        return render_template("base.html")
    if request.endpoint in LIBRES:
        return None
    for chemin, permission in PAGES.items():
        if request.path == chemin or request.path.startswith(chemin + "/"):
            if permission in g.droits:
                return None
            break
    return redirect("/")  # page non autorisée : retour dans son espace


@bp.app_context_processor
def pour_les_pages():
    def peut(permission):
        return g.get("role") == "admin" or permission in g.get("droits", set())
    return {"est_admin": g.get("role") == "admin", "peut": peut}


def _choisies():
    return ",".join(p for p in request.form.getlist("permissions") if p in PERMISSIONS)


@bp.get("/utilisateurs")
def page():
    with db.connexion() as cnx:
        comptes = cnx.execute(
            "SELECT identifiant, role, permissions FROM utilisateur "
            "ORDER BY identifiant").fetchall()
    return render_template("utilisateurs.html", comptes=comptes,
                           permissions=PERMISSIONS)


@bp.post("/utilisateurs/ajouter")
def ajouter():
    identifiant = request.form.get("identifiant", "").strip().lower()
    if len(identifiant) > 50:
        flash("Identifiant trop long (50 caractères maximum)", "erreur")
        return redirect("/utilisateurs")
    reussi, message = auth.creer_compte(identifiant,
                                        request.form.get("mot_de_passe", ""))
    if reussi:
        with db.connexion() as cnx:
            cnx.execute("UPDATE utilisateur SET permissions = %s WHERE identifiant = %s",
                        (_choisies(), identifiant))
    flash(message, "succes" if reussi else "erreur")
    return redirect("/utilisateurs")


@bp.post("/utilisateurs/modifier")
def modifier():
    with db.connexion() as cnx:
        cnx.execute("UPDATE utilisateur SET permissions = %s "
                    "WHERE identifiant = %s AND role <> 'admin'",
                    (_choisies(), request.form["identifiant"]))
    flash("Permissions enregistrées", "succes")
    return redirect("/utilisateurs")


@bp.post("/utilisateurs/supprimer")
def supprimer():
    with db.connexion() as cnx:
        cnx.execute("DELETE FROM utilisateur WHERE identifiant = %s AND role <> 'admin'",
                    (request.form["identifiant"],))
    flash("Compte supprimé", "succes")
    return redirect("/utilisateurs")