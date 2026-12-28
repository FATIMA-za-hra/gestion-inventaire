from decimal import Decimal

from sauvegarde import connecter


def _verrouiller(conn, reference):
    """Bloque l'article jusqu'à la fin de l'opération."""
    ligne = conn.execute(
        "SELECT id_article, actif FROM article WHERE reference = %s FOR UPDATE",
        (reference,),
    ).fetchone()
    if ligne is None:
        raise ValueError("Article introuvable.")
    return ligne


def _verifier_stock(conn, id_article):
    """Le stock ne doit être négatif à aucune date."""
    minimum = conn.execute(
        """
        SELECT a.stock_initial + COALESCE((
            SELECT MIN(cumul) FROM (
                SELECT SUM(CASE WHEN type_mouvement = 'ENTREE'
                                THEN quantite ELSE -quantite END)
                       OVER (ORDER BY date_mouvement, id_mouvement) AS cumul
                FROM mouvement
                WHERE id_article = a.id_article AND statut = 'VALIDE'
            ) AS t
        ), 0)
        FROM article a WHERE a.id_article = %s
        """,
        (id_article,),
    ).fetchone()[0]
    if minimum < 0:
        raise ValueError("Stock insuffisant.")


def _enregistrer(type_mouvement, reference, quantite, motif, date):
    quantite = Decimal(str(quantite))
    if quantite <= 0:
        raise ValueError("La quantité doit être positive.")
    with connecter() as conn:  # une erreur annule toute l'opération
        id_article, actif = _verrouiller(conn, reference)
        if not actif:
            raise ValueError("Article désactivé.")
        conn.execute(
            """
            INSERT INTO mouvement (id_article, type_mouvement, quantite,
                                   date_mouvement, motif)
            VALUES (%s, %s, %s, COALESCE(%s::timestamp, LOCALTIMESTAMP), %s)
            """,
            (id_article, type_mouvement, quantite, date, motif),
        )
        _verifier_stock(conn, id_article)


def entree(reference, quantite, motif="", date=None):
    _enregistrer("ENTREE", reference, quantite, motif, date)


def sortie(reference, quantite, motif="", date=None):
    _enregistrer("SORTIE", reference, quantite, motif, date)


def annuler(id_mouvement, motif):
    if not motif.strip():
        raise ValueError("Le motif d'annulation est obligatoire.")
    with connecter() as conn:
        ligne = conn.execute(
            "SELECT a.reference FROM mouvement m "
            "JOIN article a USING (id_article) WHERE m.id_mouvement = %s",
            (id_mouvement,),
        ).fetchone()
        if ligne is None:
            raise ValueError("Mouvement introuvable.")
        id_article, _ = _verrouiller(conn, ligne[0])
        resultat = conn.execute(
            """
            UPDATE mouvement
            SET statut = 'ANNULE', date_annulation = LOCALTIMESTAMP,
                motif_annulation = %s
            WHERE id_mouvement = %s AND statut = 'VALIDE'
            """,
            (motif.strip(), id_mouvement),
        )
        if resultat.rowcount == 0:
            raise ValueError("Mouvement déjà annulé.")
        _verifier_stock(conn, id_article)


def lister(limite=10):
    with connecter() as conn:
        return conn.execute(
            """
            SELECT m.id_mouvement, a.reference, m.type_mouvement,
                   m.quantite, m.date_mouvement::date, m.statut
            FROM mouvement m JOIN article a USING (id_article)
            ORDER BY m.date_mouvement DESC LIMIT %s
            """,
            (limite,),
        ).fetchall()


if __name__ == "__main__":
    for id_m, ref, type_m, qte, date, statut in lister():
        print(f"{id_m} | {ref} | {type_m} | {qte} | {date} | {statut}")