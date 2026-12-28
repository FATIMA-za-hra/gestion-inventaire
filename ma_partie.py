"""Menu console de ma partie."""
import alertes
import approvisionnement
import fournisseurs
import prevision
import rapports
import services


def saisir_fournisseur():
    return {champ: input(f"{champ} : ").strip() for champ in fournisseurs.CHAMPS}


def main():
    for numero, motif in services.charger()["rejets"]:
        print(f"Ligne {numero} rejetée : {motif}")

    while True:
        print("\n1. Fournisseurs\n2. Analyse de la consommation\n3. Alertes"
              "\n4. Approvisionnements\n5. Changer le statut d'une commande"
              "\n6. Rapport\n7. Graphiques\n8. Ajouter un fournisseur\n0. Quitter")
        choix = input("Choix : ").strip()
        donnees = services.charger()
        config, resultats, achats = donnees["config"], donnees["resultats"], donnees["achats"]

        if choix == "1":
            fournisseurs.afficher(donnees["fournisseurs"])
            identifiant = input("Id à modifier (Entrée pour ignorer) : ").strip()
            if identifiant:
                delai = input("Nouveau délai en jours : ").strip()
                print(fournisseurs.modifier_delai(donnees["fournisseurs"], identifiant, delai)[1])
        elif choix == "2":
            rapports.afficher_tableau(resultats)
        elif choix == "3":
            for a in alertes.mettre_a_jour(achats, config):
                print(f"{a['reference']} | {a['statut']} | commander {a['quantite']}")
        elif choix == "4":
            principaux = fournisseurs.fournisseurs_principaux()
            approvisionnement.afficher(approvisionnement.proposer(achats, principaux, config["date_reference"]))
        elif choix == "5":
            identifiant = input("Id de la commande : ").strip()
            statut = input("Nouveau statut : ").strip().upper()
            print(approvisionnement.changer_statut(identifiant, statut)[1])
        elif choix == "6":
            print(rapports.generer_rapport(resultats, config))
        elif choix == "7":
            d1, d2 = config["delais_simules_jours"]
            rapports.graphique_stock_seuil(resultats)
            reference = input("Référence : ").strip().upper()
            rapports.graphique_evolution(donnees["mouvements"], reference, services.stock_a_date)
            s1, s2 = (prevision.analyser(donnees["articles"], donnees["mouvements"], donnees["stocks"], config, d)
                      for d in (d1, d2))
            rapports.graphique_delais(s1, s2, d1, d2)
        elif choix == "8":
            print(fournisseurs.ajouter(donnees["fournisseurs"], saisir_fournisseur())[1])
        elif choix == "0":
            break
        else:
            print("Choix invalide")


if __name__ == "__main__":
    main()