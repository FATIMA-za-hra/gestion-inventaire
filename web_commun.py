from flask import flash


def executer(action, message):
    """Lance une action et affiche le résultat en haut de la page."""
    try:
        action()
        flash(message, "succes")
    except Exception as erreur:
        flash(str(erreur), "erreur")


def nombre(champ, defaut=None):
    return champ.strip().replace(",", ".") or defaut
