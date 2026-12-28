"""Authentification. Créer un compte : python auth.py"""
import json
import os
import secrets
from getpass import getpass

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

import db

FICHIER = "data/utilisateurs.json"
FICHIER_CLE = "secret.key"

bp = Blueprint("auth", __name__)


def cle_secrete():
    """Clé propre à chaque poste, jamais envoyée sur GitHub."""
    if not os.path.exists(FICHIER_CLE):
        with open(FICHIER_CLE, "w", encoding="utf-8") as f:
            f.write(secrets.token_hex(32))
    with open(FICHIER_CLE, encoding="utf-8") as f:
        return f.read().strip()


def _lire_fichier():
    try:
        with open(FICHIER, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def lire_hash(identifiant):
    if db.actif():
        return db.lire_hash(identifiant)
    return _lire_fichier().get(identifiant)


def creer_compte(identifiant, mot_de_passe):
    identifiant = identifiant.strip().lower()
    if not identifiant:
        return False, "Identifiant obligatoire"
    if len(mot_de_passe) < 8:
        return False, "Le mot de passe doit contenir au moins 8 caractères"
    if lire_hash(identifiant):
        return False, "Ce compte existe déjà"
    empreinte = generate_password_hash(mot_de_passe)
    if db.actif():
        db.ajouter_utilisateur(identifiant, empreinte)
    else:
        comptes = _lire_fichier()
        comptes[identifiant] = empreinte
        with open(FICHIER, "w", encoding="utf-8") as f:
            json.dump(comptes, f, indent=2)
    return True, "Compte créé"


@bp.before_app_request
def proteger():
    """Toutes les pages exigent une connexion, sauf la page de connexion et le CSS."""
    if request.endpoint not in ("auth.connexion", "static") and "utilisateur" not in session:
        return redirect(url_for("auth.connexion"))


@bp.route("/connexion", methods=["GET", "POST"])
def connexion():
    if request.method == "POST":
        identifiant = request.form.get("identifiant", "").strip().lower()
        empreinte = lire_hash(identifiant)
        if empreinte and check_password_hash(empreinte, request.form.get("mot_de_passe", "")):
            session.clear()
            session["utilisateur"] = identifiant
            return redirect("/")
        flash("Identifiant ou mot de passe incorrect")
    return render_template("connexion.html")


@bp.route("/deconnexion", methods=["POST"])
def deconnexion():
    session.clear()
    return redirect(url_for("auth.connexion"))


if __name__ == "__main__":
    nom = input("Identifiant : ")
    mot_de_passe = getpass("Mot de passe (invisible) : ")
    if mot_de_passe != getpass("Confirmer : "):
        print("Les mots de passe sont différents")
    else:
        print(creer_compte(nom, mot_de_passe)[1])