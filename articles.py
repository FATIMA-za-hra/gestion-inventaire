from sauvegarde import connecter


def lister(recherche=""):
    """Articles actifs, filtrés par référence, nom ou catégorie."""
    motif = f"%{recherche}%"
    with connecter() as conn:
        return conn.execute(
            """
            SELECT v.reference, v.nom, v.categorie, v.stock_disponible, v.etat_stock
            FROM v_etat_stock v
            JOIN article a ON a.id_article = v.id_article
            WHERE a.actif
              AND (v.reference ILIKE %s OR v.nom ILIKE %s OR v.categorie ILIKE %s)
            ORDER BY v.reference
            """,
            (motif, motif, motif),
        ).fetchall()


def ajouter(reference, nom, categorie, stock_initial=0, stock_securite=0,
            prix=None, description=None):
    if not (reference.strip() and nom.strip() and categorie.strip()):
        raise ValueError("Référence, nom et catégorie sont obligatoires.")
    with connecter() as conn:
        conn.execute(
            """
            INSERT INTO article (reference, nom, categorie, description,
                                 stock_initial, stock_securite, prix_unitaire)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (reference.strip(), nom.strip(), categorie.strip(), description,
             stock_initial, stock_securite, prix),
        )


def modifier(reference, nom, categorie, stock_securite, prix=None, description=None):
    if not (nom.strip() and categorie.strip()):
        raise ValueError("Nom et catégorie sont obligatoires.")
    with connecter() as conn:
        resultat = conn.execute(
            """
            UPDATE article
            SET nom = %s, categorie = %s, stock_securite = %s,
                prix_unitaire = %s, description = %s,
                updated_at = CURRENT_TIMESTAMP
            WHERE reference = %s
            """,
            (nom.strip(), categorie.strip(), stock_securite, prix,
             description, reference),
        )
        if resultat.rowcount == 0:
            raise ValueError("Article introuvable.")


def desactiver(reference):
    """On ne supprime pas : l'historique doit être conservé."""
    with connecter() as conn:
        resultat = conn.execute(
            "UPDATE article SET actif = FALSE, updated_at = CURRENT_TIMESTAMP "
            "WHERE reference = %s",
            (reference,),
        )
        if resultat.rowcount == 0:
            raise ValueError("Article introuvable.")


if __name__ == "__main__":
    for ref, nom, categorie, stock, etat in lister():
        print(f"{ref} | {nom} | {categorie} | stock : {stock} | {etat}")