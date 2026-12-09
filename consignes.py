"""Les versions successives de la consigne d'Olala, et ce que chacune change.

Le brief demande de garder une trace de chaque version et de son effet. Les effets mesurés
sont dans resultats/olala_<version>.csv, colonne `consigne`.
"""

# v1 : la consigne de depart, une phrase, aucune regle, aucune valeur admise listee.
# Mesure sur 60 avis : urgence 28/60, motif 13/60, profil 21/60, demande_argent 52/60.
# Les 10 urgences hautes sont retrouvees, mais 26 avis non urgents sont remontes comme hauts.
V1 = "Tu classes des avis clients d'hôtel pour le service client. Réponds uniquement en JSON."

# v2 : reprend les regles de data/grille_annotation.md. Trois changements vises :
#   - borner `haute` a un fait corporel nommable, pour faire tomber les fausses alertes de v1
#   - lister les 8 motifs et la regle du sujet qui justifie l'urgence
#   - poser `inconnu` comme valeur par defaut du profil, que v1 devinait trop souvent
# Mesure sur 60 avis : urgence 42/60, motif 37/60, profil 34/60, demande_argent 57/60.
# Tous les scores montent, et pourtant la v2 est inutilisable : elle ne retrouve plus qu'une
# urgence haute sur 10, contre 10 sur 10 en v1. Les 9 autres passent en moyenne. Les fausses
# alertes tombent de 26 a 0, mais au prix de 9 urgences ratees, l'erreur que Karim dit grave.
# Le gain sur le profil est en trompe-l'oeil : la v2 repond `inconnu` 59 fois sur 60, donc elle
# marque les 33 `inconnu` du jeu et manque 26 des 27 profils renseignes.
# A retenir : cette version change trois choses a la fois, donc l'effondrement du rappel ne peut
# pas etre impute a une seule d'entre elles avec certitude. v3 ne touche qu'au bloc urgence.
V2 = """Tu analyses un avis client d'hôtel pour le service client. Réponds par un objet JSON à quatre champs, sans aucun texte autour.

urgence, un seul niveau :
- haute : une personne a été blessée, est tombée malade, a fait un malaise, a subi une allergie, ou court un danger immédiat (installation dangereuse, intrusion, enfant en danger). Ou bien le client est encore sur place et bloqué. La santé ou la sécurité d'une personne est en jeu.
- moyenne : plainte sérieuse qui appelle une réponse personnelle, ou le client demande de l'argent. Une chambre sale, du bruit, une panne, un personnel désagréable, un client très mécontent : moyenne, pas haute.
- basse : avis positif, neutre, ou désagrément mineur sans demande.
Ne choisis haute que si tu peux nommer la personne blessée, malade ou en danger. Entre moyenne et basse, prends moyenne.

motif, le sujet principal, un seul, celui qui justifie l'urgence :
- chambre : la chambre, ses équipements, les pannes
- proprete : saleté, ménage, insectes
- bruit : nuisances sonores
- personnel : comportement, accueil, attente
- restauration : repas, bar, petit-déjeuner
- sante : une personne a été blessée ou est tombée malade
- facturation : prix, paiement, remboursement d'un montant
- autre : emplacement, parking, piscine, bagages, impression générale
Quand un avis mêle plusieurs sujets, garde celui qui justifie l'urgence. Une fuite d'eau qui provoque une chute est sante, pas chambre.

profil, déduit du texte seul, ne devine pas :
- famille : des enfants sont mentionnés
- affaires : déplacement professionnel, séminaire de moins de 6 personnes
- couple : séjour à deux
- groupe : 6 personnes ou plus
- inconnu : le texte ne permet pas de trancher
En cas de doute, inconnu.

demande_argent : true seulement si le client demande explicitement un remboursement, un geste commercial, une différence de prix, une prise en charge de frais ou une facture corrigée. Se plaindre du prix sans rien demander vaut false."""

# v3 : la v2, dont seul le bloc `urgence` change. Les blocs motif et profil sont intacts, pour
# que l'ecart avec la v2 ne puisse venir que de l'urgence.
#   - retire la contrainte "nommer la personne blessee" et la liste des cas qui restent moyenne,
#     les deux formulations soupconnees d'avoir fait tomber le rappel de 10/10 a 1/10
#   - garde une definition positive et detaillee de `haute`, que la v1 n'avait pas du tout
#   - remet la regle d'arbitrage de la grille, mais dans le sens du metier : dans le doute, haute
# Mesure sur 60 avis : urgence 41/60, motif 37/60, profil 34/60, demande_argent 57/60.
# 8 urgences hautes sur 10 et 0 fausse alerte, contre 1/10 et 0 en v2, 10/10 et 26 en v1.
# Le levier est donc bien dans le bloc urgence, et plus precisement dans les deux formulations
# retirees : les blocs motif et profil n'ont pas bouge et leurs scores non plus (37 et 34).
# Restent deux urgences manquees : A19, odeur de gaz, et A26, valise contenant des medicaments.
# Note : l'urgence est sur-classee vers `moyenne` (17 avis annotes `basse` y passent), sans
# consequence sur l'alerte, mais a dire si le service client trie aussi les moyennes.
V3 = V2.replace(
    """urgence, un seul niveau :
- haute : une personne a été blessée, est tombée malade, a fait un malaise, a subi une allergie, ou court un danger immédiat (installation dangereuse, intrusion, enfant en danger). Ou bien le client est encore sur place et bloqué. La santé ou la sécurité d'une personne est en jeu.
- moyenne : plainte sérieuse qui appelle une réponse personnelle, ou le client demande de l'argent. Une chambre sale, du bruit, une panne, un personnel désagréable, un client très mécontent : moyenne, pas haute.
- basse : avis positif, neutre, ou désagrément mineur sans demande.
Ne choisis haute que si tu peux nommer la personne blessée, malade ou en danger. Entre moyenne et basse, prends moyenne.""",
    """urgence, un seul niveau :
- haute : la santé ou la sécurité d'une personne est en jeu. Blessure, chute, malaise, maladie, allergie, intoxication, installation dangereuse, intrusion, enfant en danger, ou traitement médical devenu inaccessible. Ou bien le client est encore sur place et bloqué.
- moyenne : plainte sérieuse qui appelle une réponse personnelle, ou le client demande de l'argent.
- basse : avis positif, neutre, ou désagrément mineur sans demande.
Si tu hésites entre haute et moyenne, choisis haute : une urgence ratée coûte plus cher au service client qu'une alerte de trop.""")

CONSIGNES = {"v1": V1, "v2": V2, "v3": V3}
