# Recommandation : brique d'analyse de priorité des avis

Pour : Karim — Rédigé par : Alexandre BERRIAU

## En une phrase

Kev-4B pour les quatre champs, alerte si P(urgence haute) ≥ 0,15 : sur mes 60 avis de test il retrouve les 10 urgences hautes au prix de 5 alertes inutiles, en 6,8 secondes par avis, sans rien envoyer à l'extérieur.

## Modèle retenu, champ par champ

| Champ | Modèle et réglage | Ce qu'on peut promettre (chiffres) |
|---|---|---|
| Urgence | Kev-4B, seuil 0,15 | 10 urgences hautes sur 10. 15 alertes pour 60 avis, 2 sur 3 sont justes. Aucune urgence haute classée `basse`. |
| Motif | Kev-4B | 43 sur 60. Facturation 7/8, propreté 5/5, bruit 3/3. |
| Profil | Kev-4B, indicatif | 16 sur les 27 avis où un profil est identifiable. |
| Demande d'argent | Kev-4B | 56 sur 60. Olala fait deux avis de mieux, pas de quoi lancer un second modèle. |

## Ce qu'on ne peut pas promettre

Le 10 sur 10 est mesuré sur 10 urgences, et le seuil a été réglé sur ces mêmes 60 avis : c'est un ordre de grandeur, pas une garantie.

Le profil n'est pas exploitable, et sur les 11 ratés communs aux deux modèles, 6 sont des `couple` que rien n'indique dans le texte.

La santé est mal routée : Kev en retrouve 1 sur 4. Olala les trouve tous, mais étiquette 9 avis `sante` à tort, donc je ne propose pas ce filet tant que la grille n'a pas de motif « sécurité ».

## Coût

6,8 s par avis sur un portable 8 cœurs sans carte graphique. 60 avis par jour : 7 minutes. 1 000 avis : 1 h 53 et 85 Wh, deux centimes d'électricité.

## Ce qu'il faut prévoir autour

Le modèle trie, il ne décide pas : toute alerte `haute` est lue par un humain, et `demande_argent` ne déclenche jamais un remboursement automatique.

Relevé hebdomadaire des fausses alertes, et 20 avis `basse` ou `moyenne` relus au hasard chaque semaine : c'est le seul moyen de voir les urgences ratées. Au-delà de 5 fausses alertes pour 60 avis, je monte le seuil à 0,20, ce qui donne 9 sur 10 et zéro fausse alerte.

À trois mois, 200 avis annotés avec une grille corrigée, et on revérifie le seuil dessus.
