from sauvegarde import connecter


def lister():
    """Retourne les catégories avec leur nombre d'articles."""
    with connecter() as conn:
        return conn.execute(
            "SELECT categorie, COUNT(*) FROM article "
            "GROUP BY categorie ORDER BY categorie"
        ).fetchall()


def renommer(ancien, nouveau):
    """Renomme une catégorie dans tous ses articles."""
    nouveau = nouveau.strip()
    if not nouveau:
        raise ValueError("Le nom est obligatoire.")
    with connecter() as conn:
        conn.execute(
            "UPDATE article SET categorie = %s, updated_at = CURRENT_TIMESTAMP "
            "WHERE categorie = %s",
            (nouveau, ancien),
        )


if __name__ == "__main__":
    for nom, total in lister():
        print(f"- {nom} : {total} article(s)")