# Fiche de veille — modèles de décision de type Jev

**Date :** 09/12/2026 · **Binôme :** Alexandre - Hamza - Wassim · **Requêtes et lieux de recherche :** recherche web « JEV decision model open source », « llama.cpp systemone endpoint », « modèle de décision multilingue français ». Puis les fiches Hugging Face et les dépôts GitHub à la source, pour la licence déclarée et les dates. Point de départ non prévu : le code de `transformers` 5.24.1 déjà installé dans le venv de M2B2, qui contient `models/jev/` et `pipelines/decision.py`. C'est lui qui a donné les bons noms à chercher, plutôt que les blogs.

## Principe

Un LLM génératif écrit sa réponse token par token. Pour dire « urgence haute » il doit produire ces mots, et on ne sait pas s'il hésitait.

Un modèle de décision fait autre chose : on lui donne un `state` (le texte de l'avis) et des questions typées avec leurs options, il fait **une seule passe avant**, lit les scores des étiquettes à une position marquée du prompt, softmax. Aucun texte généré.

Trois types de questions dans l'API dite System One, commune à ces modèles : `noul` rend la probabilité que ce soit vrai, `choice` une probabilité par option (2 à 16 selon le modèle), `score` une espérance de niveau sur une échelle ordonnée.

Deux conséquences pour Karim :

- **Le compromis devient un réglage.** La sortie est une distribution, pas une étiquette. On ne subit pas l'argmax : on choisit un seuil sur P(urgence = haute). Seuil bas, moins d'urgences ratées et plus de fausses alertes. Olala avec sa sortie JSON n'offre pas ce levier.
- **Le coût est fixe.** Une passe avant par question, pas de décodage. Les tailles utiles vont de 144 M à 4 Md de paramètres, contre 9 Md et plus pour le modèle de référence.

Côté outillage, le support est arrivé des deux côtés en octobre 2026 : `pipeline("decision", ...)` dans transformers, et un endpoint natif `POST /v1/systemone` dans `llama-server` (PR llama.cpp 29818, fusionnée le 02/10/2026).

## Modèles recensés

| Modèle | Base, taille | Licence (code et poids) | Dernière mise à jour | CPU seul | Français | Installé | Source, consultée le 08/12/2026 |
|---|---|---|---|---|---|---|---|
| **ggml-org/Kev-4B-GGUF** | Qwen3.5-4B-Base ; 3,03 Go en Q4_K_M, 4,48 Go en Q8_0 | Apache-2.0 pour les deux | non datée ; collection mise à jour le 12/10/2026 | Oui, `llama serve -hf` ; latence non annoncée | Non indiqué ; backbone Qwen3.5 multilingue de fait | **retenu** | [carte du modèle](https://huggingface.co/ggml-org/Kev-4B-GGUF) |
| ggml-org/Kev-0.8B-GGUF | 0,8 Md ; 812 Mo en Q8_0 | Apache-2.0 pour les deux | non datée | Oui, même commande | Non indiqué | non, repli | [tableau comparatif](https://github.com/laurentvv/compare-IA-decision) |
| ggml-org/Julia-1-GGUF | mmBERT-small, 144 M ; 168 Mo en Q8_0 | Apache-2.0 pour les deux | non datée | Oui, le plus léger du lot | Probable par le backbone mmBERT, aucun chiffre publié | non, contre-épreuve | [tableau comparatif](https://github.com/laurentvv/compare-IA-decision) |
| hindsight-ai/hs-decide-1-flash | Qwen3.5-0.8B, 0,9 Md, BF16 | Poids Apache-2.0, code non indiqué | 27/11/2026 | Oui par transformers, une requête à la fois ; **pas de GGUF officiel** | **Oui, le seul à lister `fr`** (en, es, fr, de, pt, ja, ko, zh), sans chiffre par langue | non, plan B | [carte du modèle](https://huggingface.co/hindsight-ai/hs-decide-1-flash) |
| autotrust/JEV-9B | Qwen3.5-9B gelé + LoRA r=16 et tête 24 emplacements ; **18 Go** | Poids Apache-2.0, code non indiqué | non datée ; dernière date citée 11/10/2026 | **Non documenté** : toutes les mesures sur B200 | « English-centric », multilinguisme « non mesuré systématiquement » | non | [carte du modèle](https://huggingface.co/autotrust/JEV-9B) |

Trois points relevés au passage :

- **Aucune fiche ne publie de chiffre en français.** Y compris celle qui liste `fr`. Le critère ne départage pas sur le papier, seulement sur nos 60 avis.
- **Les seuls temps mesurés sur processeur portent sur d'autres modèles que ceux du tableau** : 28 à 130 ms pour `feder-cr/jev` sur un Core Ultra 7 255H, 1 403 ms pour un fine-tune génératif de 0,9 Md en Q4_K_M sur 4 threads. Un facteur 10 entre deux modèles de taille voisine : la mesure dépend plus du type de modèle que du nombre de paramètres.
- **Les noms se ressemblent et se contredisent** : deux projets différents s'appellent OpenJev, et la page de `autotrust/JEV-9B` s'intitule `AutoTrust-Decider-Mini-9B`. Vérifier le nom exact avant de citer un modèle en soutenance.

## Fiabilité des sources

**Retenu.** Les fiches Hugging Face et les dépôts GitHub, pour la licence déclarée et les tailles. Et le code de `transformers` en local, source la moins discutable sur ce qui existe vraiment : `MODEL_FOR_DECISION_MAPPING_NAMES` liste les backbones supportés, et la docstring de `DecisionPipeline` confirme qu'un modèle de chat ordinaire peut répondre via les logits des étiquettes, sans tête dédiée. Sa doc prévient aussi que la pipeline est **expérimentale**, API modifiable sans préavis : à dire à Karim avant toute mise en production.

**Retenu avec réserve.** `laurentvv/compare-IA-decision`, pour sa liste de GGUF et leurs licences. Annonce 10 000 décisions sur 5 modèles, mais ne publie ni le tableau de résultats ni son matériel. Bon pour la liste, pas pour un classement.

**Écarté.** Les reprises d'actualité en tête de recherche (modelsystem.one, vibehacker.com, aicoder.com, explainx.ai) : même contenu recopié, dates contradictoires sur le port du serveur. Tranché sur la fiche du modèle.

## Critères de choix et modèle retenu

Par ordre d'importance, les deux premiers étant éliminatoires :

1. **Licence des poids commerciale.** Karim veut vendre la brique. Apache-2.0 exigé.
2. **Processeur seul, sans rien entraîner.** C'est la contrainte du brief.
3. **La même chaîne d'outils qu'Olala.** On compile déjà une build précise de llama.cpp pour la tâche 3. Un GGUF servi par le `/v1/systemone` de `llama-server` n'ajoute aucun outil, aucun second venv, un seul format de requête. Un modèle qui n'existe qu'en PyTorch ferait comparer deux runtimes au lieu de deux modèles à la tâche 6.
4. **Probabilité par option.** C'est le levier de la tâche 5, sinon le brief n'a plus de question 5.
5. **Français.** Non décidable sur le papier, voir plus haut.

**Retenu : `ggml-org/Kev-4B-GGUF` en Q4_K_M, 3,03 Go.** Poids Apache-2.0. GGUF publié par ggml-org, donc par l'équipe de llama.cpp elle-même, et non par un tiers. Servi par la build qu'on installe de toute façon. Les trois types de questions couvrent nos quatre champs sans contorsion.

Correspondance prévue avec la grille d'annotation :

| Champ | Type | Options | Ce qu'on lit |
|---|---|---|---|
| `urgence` | `choice` | basse, moyenne, haute | P(haute), à seuiller |
| `motif` | `choice` | les 8 valeurs de la grille | argmax |
| `profil` | `choice` | les 5 valeurs de la grille | argmax, `inconnu` si la distribution est plate |
| `demande_argent` | `noul` | — | P(vrai), à seuiller |

Le réglage porte sur la seule question `urgence` : on déclenche l'alerte dès que P(haute) dépasse un seuil s, au lieu de prendre l'option la plus probable. Faire varier s de 0,5 vers 0,1 trace la courbe rappel contre fausses alertes, et c'est elle qui répond à la phrase de Karim sur les dix fausses alertes par jour.

Deux chiffres à produire par valeur de s : urgences hautes retrouvées sur les 10 du jeu annoté, et avis non urgents remontés à tort.

Les classes sont déséquilibrées, et ça change la lecture : 10 urgences hautes sur 60, 10 demandes d'argent, et sur le motif 17 `personnel` contre 2 `restauration`. Une urgence ratée coûte 10 points de rappel ; un motif rare peut être manqué à chaque fois sans faire bouger l'exactitude globale de 3 points. De quoi refuser d'avance le score unique, à la tâche 7.

**Repli, dans cet ordre.** Au-dessus d'une seconde par avis : `Kev-0.8B-GGUF` (812 Mo), puis `Julia-1-GGUF` (168 Mo). Si le français décroche nettement : `hs-decide-1-flash`, au prix d'un second venv en transformers.

Écartés :

- `ggml-org/OpenJev-GGUF` : **CC-BY-NC-4.0** et 28,6 Go. Éliminatoire deux fois.
- `autotrust/JEV-9B` et `JEV-27B` : 18 et 54 Go, mesures sur B200 seulement. C'est pourtant la référence que Karim a en tête, donc à nommer devant lui.
- `feder-cr/jev` (« jevos ») : le mieux documenté sur processeur, 1 Go de RAM, 28 à 130 ms, binaire sans Python, code MIT. Écarté parce que la **licence des poids n'est pas indiquée**. Premier remplaçant si elle apparaît.
- `GhostScientist/jev-decisions-v2` : rend **une lettre**, pas une probabilité. Tue le critère 4.
- `alanhuangya/OpenJev-4B` : « English only » sur sa propre page. `shenjunhao/OpenJev-4B` et `yeyan00/Jev-Decision` : pile CUDA.
- `t-tech/T-Decision-1-0.8B-GGUF` : russe et anglais, sinon bon sur tout le reste. `vllm-sr/Decision-1.0-Kai-0.6B` : plafond de 1 024 tokens par requête.

## Ce que nous n'avons pas pu vérifier

- La latence et la RAM du modèle retenu : rien sur sa fiche, et pas de date de publication non plus. Objet de la tâche 6.
- Sa qualité en français : aucun chiffre publié. Nos 60 avis seront la seule mesure, sur un échantillon trop petit pour autre chose qu'un ordre de grandeur.
- La calibration sur notre domaine. Les ECE annoncés ailleurs (0,013 pour OpenJev-4B, 3,34 pour T-Decision-1) sont mesurés en anglais ou en russe, sur du service client générique. Rien ne dit qu'une probabilité de 0,7 vaille 0,7 sur des avis d'hôtel en français. Raison de plus de régler le seuil sur nos données.
- La sensibilité à l'ordre des options : 11,5 % de réponses changées à 16 options pour JEV-9B, et un avertissement sur la fiche de Kai. Notre question `motif` a 8 options, on est dans la zone. À tester en permutant l'ordre, au moins une fois.
