"""Appel d'Olala mini en local, avec une sortie JSON imposée par un schéma.

Exemple fourni pour la tâche 3 : il suppose que la version de llama.cpp qui prend en charge Olala
est compilée, et que LLAMA_EXE et OLALA_GGUF sont renseignés dans .env.
"""
import json
import os
import re
import subprocess
import time
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).parent
load_dotenv(ROOT / ".env")
SCHEMA = ROOT / "schema_avis.json"


def classer_olala(texte: str, consigne: str, n_max: int = 160) -> tuple[dict, float]:
    """Classe un avis. Renvoie (réponse décodée, secondes). Réponse vide si le JSON est illisible."""
    commande = [
        os.environ["LLAMA_EXE"], "-m", os.environ["OLALA_GGUF"],
        "--jinja", "-st", "-rea", "off",           # un seul tour, sans raisonnement
        "-sys", consigne, "-p", "Avis : " + texte,
        "-jf", str(SCHEMA),                         # la sortie doit respecter le schéma
        "-n", str(n_max), "-t", os.environ.get("THREADS", "6"), "-c", "4096",
        "--temp", "0.8", "--top-p", "0.9", "--top-k", "40",  # réglages conseillés sur la fiche du modèle
        "--no-display-prompt",
    ]
    debut = time.perf_counter()
    sortie = subprocess.run(commande, capture_output=True, text=True, encoding="utf-8", errors="replace")
    secondes = time.perf_counter() - debut
    blocs = re.findall(r"\{.*\}", sortie.stdout, re.S)
    try:
        return json.loads(blocs[-1]), secondes
    except (IndexError, json.JSONDecodeError):
        return {}, secondes
