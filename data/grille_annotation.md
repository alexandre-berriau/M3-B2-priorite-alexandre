# Grille d'annotation des avis (M3-B2)

Chaque avis de `avis_annotes.csv` a été annoté à la main par une seule personne, selon les règles ci-dessous. Certains cas sont discutables : c'est voulu, et c'est à examiner lors de l'analyse des erreurs.

## `urgence`

| Valeur | Règle |
|---|---|
| `haute` | La santé ou la sécurité d'une personne est en jeu (blessure, malaise, allergie, danger dans la chambre, intrusion), ou le client est encore sur place et bloqué. |
| `moyenne` | Plainte sérieuse qui appelle une réponse personnelle, ou demande d'argent (remboursement, geste commercial, facture à corriger). |
| `basse` | Avis positif, neutre, ou désagrément mineur sans demande. |

En cas d'hésitation entre deux niveaux, le niveau le plus élevé a été retenu.

## `motif` : le sujet principal, un seul

`chambre` (chambre, équipements, pannes), `proprete`, `bruit`, `personnel` (comportement, accueil, attente), `restauration`, `sante` (une personne a été blessée ou malade), `facturation` (prix, paiement, remboursement d'un montant), `autre` (emplacement, parking, piscine, bagages, impression générale).

Quand un avis mêle plusieurs sujets, le motif est celui qui justifie l'urgence. Exemple : une fuite d'eau qui provoque une chute est classée `sante`, pas `chambre`.

## `profil`

`famille` (enfants mentionnés), `affaires` (déplacement professionnel, séminaire d'entreprise de moins de 6 personnes), `couple`, `groupe` (6 personnes ou plus), `inconnu` (l'avis ne permet pas de le savoir). Le profil est déduit du texte seul : on ne devine pas.

## `demande_argent`

`true` si le client demande explicitement de l'argent : remboursement, geste commercial, différence de prix, prise en charge de frais, facture corrigée. Une plainte sur le prix, sans demande, vaut `false`.

## Cas discutables relevés pendant l'annotation

- Rambarde descellée : `chambre` ou `sante` ? Personne n'a été blessé, d'où `chambre`.
- Valise perdue avec des médicaments : urgence `haute` parce que le client part le lendemain sans traitement.
- Matelas défoncé et « mal au dos pendant une semaine » : douleur, mais pas de blessure ni de soin, d'où `moyenne` et `chambre`.
- Enfant sorti de la piscine par un client : l'enfant n'est pas celui de l'auteur, d'où profil `inconnu`.
- Séminaire de 25 collègues : `groupe` plutôt qu'`affaires`, au nom de la règle des 6 personnes.
