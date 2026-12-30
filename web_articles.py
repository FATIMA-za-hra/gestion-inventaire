from flask import Blueprint, Response, redirect, render_template, request
import db
import articles
import import_articles
from sauvegarde import connecter
from web_commun import executer, nombre

bp = Blueprint("articles", __name__, url_prefix="/articles")


def chercher(reference):
    with connecter() as conn:
        return conn.execute(
            "SELECT reference, nom, categorie, description, stock_initial, "
            "stock_securite, prix_unitaire FROM article WHERE reference = %s",
            (reference,)).fetchone()


def fournisseur_de(reference):
    with connecter() as conn:
        ligne = conn.execute(
            "SELECT af.id_fournisseur FROM article_fournisseur af "
            "JOIN article a USING (id_article) WHERE a.reference = %s AND af.principal",
            (reference,)).fetchone()
    return str(ligne[0]) if ligne else ""


@bp.get("")
def page():
    q = request.args.get("q", "")
    ref = request.args.get("ref")
    categorie = request.args.get("categorie", "")
    etat = request.args.get("etat", "")
    lignes = [l for l in articles.lister(q)
              if categorie in ("", l[2]) and etat in ("", l[4])]
    toutes = sorted({l[2] for l in articles.lister()})
    with connecter() as conn:
        prix = dict(conn.execute(
            "SELECT reference, prix_unitaire FROM article").fetchall())
    return render_template("articles.html", lignes=lignes, q=q,
                           categorie=categorie, etat=etat, categories=toutes,
                           prix=prix,
                           article=chercher(ref) if ref else None,
                           fournisseurs=db.lire("fournisseurs.csv"),
                           fournisseur_actuel=fournisseur_de(ref) if ref else "")


@bp.post("/enregistrer")
def enregistrer():
    f = request.form
    donnees = dict(reference=f["reference"], nom=f["nom"], categorie=f["categorie"],
                   stock_securite=nombre(f["stock_securite"], 0),
                   prix=nombre(f["prix"]), description=f["description"] or None)
    fournisseur = f.get("id_fournisseur", "")

    def enregistrer_article():
        if f["mode"] == "modifier":
            articles.modifier(**donnees)
        else:
            articles.ajouter(stock_initial=nombre(f["stock_initial"], 0), **donnees)
        if fournisseur:
            db.lier_article(donnees["reference"], fournisseur)

    executer(enregistrer_article,
             "Article modifié." if f["mode"] == "modifier" else "Article ajouté.")
    return redirect("/articles")

@bp.post("/desactiver")
def desactiver():
    executer(lambda: articles.desactiver(request.form["reference"]), "Article désactivé.")
    return redirect("/articles")


@bp.get("/modele")
def modele():
    return Response(
        import_articles.modele(), mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=modele_articles.csv"})


@bp.post("/importer")
def importer():
    fichier = request.files["fichier"]
    executer(lambda: import_articles.importer(fichier.read()), "Articles importés.")
    return redirect("/articles")