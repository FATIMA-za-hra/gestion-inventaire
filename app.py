"""Lancer : python app.py  puis ouvrir http://localhost:5000"""
from flask import Flask, redirect

import web_articles
import web_categories
import web_mouvements
import web_stock

app = Flask(__name__)
app.secret_key = "cle-locale-du-projet"

for module in (web_articles, web_categories, web_mouvements, web_stock):
    app.register_blueprint(module.bp)


@app.route("/")
def accueil():
    return redirect("/articles")


if __name__ == "__main__":
    app.run(port=5000)
