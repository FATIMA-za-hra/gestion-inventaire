"""Accès à PostgreSQL. Sans db_config.json, le projet utilise les fichiers CSV."""
import json
import os

CONFIG = "db_config.json"


def actif():
    return os.path.exists(CONFIG)


def connexion():
    import psycopg
    from psycopg.rows import dict_row

    with open(CONFIG, encoding="utf-8") as f:
        parametres = json.load(f)
    try:
        return psycopg.connect(**parametres, row_factory=dict_row, connect_timeout=5)
    except psycopg.OperationalError as erreur:
        raise RuntimeError(f"Connexion à PostgreSQL impossible : {erreur}")


REQUETES = {
    "articles.csv": """
        SELECT a.reference, a.nom AS designation, a.stock_securite::int AS stock_securite,
               f.delai_livraison_jours AS delai_jours
        FROM article a
        LEFT JOIN article_fournisseur af ON af.id_article = a.id_article AND af.principal
        JOIN fournisseur f ON f.id_fournisseur = COALESCE(af.id_fournisseur,
             (SELECT MIN(id_fournisseur) FROM fournisseur WHERE actif))
        WHERE a.actif ORDER BY a.reference""",
    "mouvements.csv": """
        SELECT m.id_mouvement::text AS id, m.date_mouvement::date::text AS date, a.reference,
               m.type_mouvement AS type, m.quantite::int AS quantite, '' AS id_annule
        FROM mouvement m JOIN article a USING (id_article)
        UNION ALL
        SELECT 'A' || m.id_mouvement, m.date_annulation::date::text, a.reference,
               'ANNULATION', NULL, m.id_mouvement::text
        FROM mouvement m JOIN article a USING (id_article)
        WHERE m.statut = 'ANNULE'
        UNION ALL
        SELECT 'I' || id_article, created_at::date::text, reference,
               'ENTREE', stock_initial::int, ''
        FROM article WHERE stock_initial > 0
        ORDER BY date""",
    "fournisseurs.csv": """
        SELECT id_fournisseur::text AS id_fournisseur, nom, telephone, email, adresse,
               delai_livraison_jours::text AS delai_livraison_jours
        FROM fournisseur WHERE actif ORDER BY fournisseur.id_fournisseur""",
    "article_fournisseur.csv": """
        SELECT a.reference, COALESCE(af.id_fournisseur,
               (SELECT MIN(id_fournisseur) FROM fournisseur WHERE actif))::text AS id_fournisseur,
               '1' AS principal
        FROM article a
        LEFT JOIN article_fournisseur af ON af.id_article = a.id_article AND af.principal""",
}


def lire(chemin):
    with connexion() as cnx:
        return cnx.execute(REQUETES[os.path.basename(chemin)]).fetchall()


def _recaler_sequence(cnx, table, colonne):
    cnx.execute(f"SELECT setval(pg_get_serial_sequence('{table}', '{colonne}'), "
                f"COALESCE(MAX({colonne}), 1)) FROM {table}")


def sauvegarder_fournisseurs(fournisseurs):
    with connexion() as cnx:
        for f in fournisseurs.values():
            cnx.execute("""
                INSERT INTO fournisseur (id_fournisseur, nom, telephone, email, adresse, delai_livraison_jours)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (id_fournisseur) DO UPDATE SET
                    nom = EXCLUDED.nom, telephone = EXCLUDED.telephone, email = EXCLUDED.email,
                    adresse = EXCLUDED.adresse, delai_livraison_jours = EXCLUDED.delai_livraison_jours""",
                        (int(f["id_fournisseur"]), f["nom"], f.get("telephone"), f.get("email"),
                         f.get("adresse"), int(f["delai_livraison_jours"])))
        _recaler_sequence(cnx, "fournisseur", "id_fournisseur")


def lire_commandes():
    with connexion() as cnx:
        return cnx.execute("""
            SELECT p.id_approvisionnement::text AS id, p.date_proposition::date::text AS date,
                   a.reference, p.id_fournisseur::text AS id_fournisseur,
                   l.quantite_proposee::int AS quantite, p.statut
            FROM approvisionnement p
            JOIN ligne_approvisionnement l USING (id_approvisionnement)
            JOIN article a USING (id_article)
            ORDER BY p.id_approvisionnement""").fetchall()


def sauvegarder_commandes(commandes):
    with connexion() as cnx:
        for c in commandes:
            numero = int(c["id"])
            cnx.execute("""
                INSERT INTO approvisionnement (id_approvisionnement, id_fournisseur, date_proposition, statut)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (id_approvisionnement) DO UPDATE SET
                    statut = EXCLUDED.statut, date_proposition = EXCLUDED.date_proposition""",
                        (numero, int(c["id_fournisseur"]), c["date"], c["statut"]))
            cnx.execute("DELETE FROM ligne_approvisionnement WHERE id_approvisionnement = %s", (numero,))
            cnx.execute("""
                INSERT INTO ligne_approvisionnement (id_approvisionnement, id_article, quantite_proposee)
                SELECT %s, id_article, %s FROM article WHERE reference = %s""",
                        (numero, int(c["quantite"]), c["reference"]))
        _recaler_sequence(cnx, "approvisionnement", "id_approvisionnement")


def synchroniser_alertes(journal):
    """Met à jour l'alerte active de chaque article au lieu d'en créer une autre."""
    with connexion() as cnx:
        for a in journal.values():
            article = cnx.execute("SELECT id_article FROM article WHERE reference = %s",
                                  (a["reference"],)).fetchone()
            if article is None:
                continue
            numero = article["id_article"]
            if a["etat"] != "OUVERTE":
                cnx.execute("""UPDATE alerte SET statut = 'CLOTUREE', date_traitement = CURRENT_TIMESTAMP
                               WHERE id_article = %s AND statut IN ('NOUVELLE', 'EN_COURS')""", (numero,))
                continue
            type_alerte = "RUPTURE" if a["statut"] == "RUPTURE" else "STOCK_FAIBLE"
            priorite = "MOYENNE" if a["statut"] == "A_COMMANDER" else "HAUTE"
            message = f"Commander {a['quantite']} (stock {a['stock']}, seuil {a['seuil']})"
            modifiees = cnx.execute("""
                UPDATE alerte SET type_alerte = %s, message = %s, priorite = %s
                WHERE id_article = %s AND statut IN ('NOUVELLE', 'EN_COURS')""",
                                    (type_alerte, message, priorite, numero)).rowcount
            if modifiees == 0:
                cnx.execute("""INSERT INTO alerte (id_article, type_alerte, message, priorite)
                               VALUES (%s, %s, %s, %s)""", (numero, type_alerte, message, priorite))


def enregistrer_previsions(resultats, config):
    with connexion() as cnx:
        for r in resultats:
            cnx.execute("""
                DELETE FROM prevision WHERE date_debut = %s AND date_fin = %s
                AND id_article = (SELECT id_article FROM article WHERE reference = %s)""",
                        (config["periode_debut"], config["periode_fin"], r["reference"]))
            cnx.execute("""
                INSERT INTO prevision (id_article, date_debut, date_fin, quantite_consommee, nb_jours,
                    consommation_moyenne, delai_utilise, stock_securite_utilise, seuil_calcule)
                SELECT id_article, %(debut)s, %(fin)s,
                       ROUND(%(conso)s::numeric * (%(fin)s::date - %(debut)s::date + 1)),
                       %(fin)s::date - %(debut)s::date + 1,
                       %(conso)s, %(delai)s, stock_securite, %(seuil)s
                FROM article WHERE reference = %(ref)s""",
                        {"debut": config["periode_debut"], "fin": config["periode_fin"],
                         "conso": r["consommation"], "delai": r["delai"],
                         "seuil": r["seuil"], "ref": r["reference"]})




def _creer_table_utilisateur(cnx):
    cnx.execute("""CREATE TABLE IF NOT EXISTS utilisateur (
                       identifiant  VARCHAR(50) PRIMARY KEY,
                       mot_de_passe VARCHAR(255) NOT NULL)""")


def lire_hash(identifiant):
    with connexion() as cnx:
        _creer_table_utilisateur(cnx)
        ligne = cnx.execute("SELECT mot_de_passe FROM utilisateur WHERE identifiant = %s",
                            (identifiant,)).fetchone()
        return ligne["mot_de_passe"] if ligne else None


def ajouter_utilisateur(identifiant, empreinte):
    with connexion() as cnx:
        _creer_table_utilisateur(cnx)
        cnx.execute("INSERT INTO utilisateur (identifiant, mot_de_passe) VALUES (%s, %s)",
                    (identifiant, empreinte))

def lier_article(reference, identifiant):
    """Définit le fournisseur principal d'un article."""
    with connexion() as cnx:
        article = cnx.execute("SELECT id_article, prix_unitaire FROM article WHERE UPPER(reference) = UPPER(TRIM(%s))",
                              (reference,)).fetchone()
        cnx.execute("UPDATE article_fournisseur SET principal = false WHERE id_article = %s",
                    (article["id_article"],))
        cnx.execute("""
            INSERT INTO article_fournisseur
                (id_article, id_fournisseur, prix_achat, delai_specifique_jours, principal)
            SELECT %s, id_fournisseur, %s, delai_livraison_jours, true
            FROM fournisseur WHERE id_fournisseur = %s
            ON CONFLICT (id_article, id_fournisseur) DO UPDATE SET principal = true""",
                    (article["id_article"], article["prix_unitaire"], int(identifiant)))


def supprimer_fournisseur(identifiant):
    with connexion() as cnx:
        cnx.execute("DELETE FROM article_fournisseur WHERE id_fournisseur = %s", (int(identifiant),))
        cnx.execute("DELETE FROM fournisseur WHERE id_fournisseur = %s", (int(identifiant),))