# Escale Atlantique — Trier les avis par priorité

> Squelette de départ du brief **M3-B2** (FastIA).

## Structure

```
data/avis_annotes.csv        # 60 avis du flux, masqués, annotés à la main
data/grille_annotation.md    # les règles d'annotation, et les cas discutables
schema_avis.json             # schéma JSON des quatre champs à produire
olala.py                     # classer_olala() : exemple d'appel d'Olala en local 
notebooks/
  01_exploration.ipynb       # binôme : Olala, consignes, modèle Jev, temps 
  02_evaluation.ipynb        # individuel : métriques, comparaison, erreurs 
resultats/                   # un CSV par modèle et par consigne (format dans LISEZMOI.md)
VEILLE_JEV.md                # gabarit de la veille 
RECOMMANDATION.md            # gabarit de la recommandation 
```

## Démarrage

```bash
cp .env.example .env
```

```bash
python -m venv .venv
```

```bash
.venv\Scripts\Activate.ps1
```

```bash
pip install -r requirements.txt
```

Olala et le modèle de type Jev ne s'installent pas avec `requirements.txt` : leur installation fait partie du travail (tâches 2, 3 et 5).

## Règle

Tout tourne sur votre poste. Les avis ne sont jamais envoyés à un service en ligne ; seuls les modèles sont téléchargés.

## Données

Avis fictifs, créés pour la formation, déjà masqués. Les annotations sont celles d'une seule personne : certaines sont discutables.
