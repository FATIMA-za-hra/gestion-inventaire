import psycopg


def connecter():
    return psycopg.connect(
        host="localhost",
        port=5432,
        dbname="inventory_db",
        user="postgres",
    )


if __name__ == "__main__":
    with connecter() as conn:
        total = conn.execute("SELECT COUNT(*) FROM article").fetchone()[0]
        print("Connexion réussie. Articles :", total)