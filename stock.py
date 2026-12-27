from sauvegarde import connecter


def stock_a_date(date):
    """Stock de chaque article à la fin du jour donné (AAAA-MM-JJ)."""
    with connecter() as conn:
        return conn.execute(
            """
            SELECT a.reference, a.nom,
                   a.stock_initial + COALESCE(SUM(
                       CASE WHEN m.type_mouvement = 'ENTREE'
                            THEN m.quantite ELSE -m.quantite END), 0)
            FROM article a
            LEFT JOIN mouvement m
                   ON m.id_article = a.id_article
                  AND m.statut = 'VALIDE'
                  AND m.date_mouvement::date <= %s::date
            WHERE a.actif
            GROUP BY a.id_article
            ORDER BY a.reference
            """,
            (date,),
        ).fetchall()


if __name__ == "__main__":
    date = input("Date (AAAA-MM-JJ) : ")
    for reference, nom, quantite in stock_a_date(date):
        print(f"{reference} | {nom} | {quantite}")