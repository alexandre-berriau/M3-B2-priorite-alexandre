"""Appel d'Olala mini en local, avec une sortie JSON imposée par un schéma.

Olala passe par `llama-server` et non par `llama-cli` : la contrainte `-jf` de la ligne de
commande applique la grammaire dès le premier token, or le gabarit du modèle commence par ses
marqueurs de canal, et le sampler échoue sur `<|im_start|>`. Le serveur, lui, déclenche la
grammaire à l'ouverture du canal `final`. Il garde aussi le modèle chargé et le cache de prompt
d'un avis à l'autre, ce qui compte pour la mesure des temps.

Suppose le fork OVH de llama.cpp compilé (l'amont ne charge pas l'architecture olala, PR 33432
toujours ouverte) et LLAMA_SERVER_EXE, OLALA_GGUF renseignés dans .env.
"""
import http.client
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).parent
load_dotenv(ROOT / ".env")
SCHEMA = json.loads((ROOT / "schema_avis.json").read_text(encoding="utf-8"))
URL = os.environ.get("OLALA_URL", "http://127.0.0.1:8080")
JOURNAL = ROOT / "llama-server.log"

_serveur = None


class OlalaErreur(RuntimeError):
    """Le serveur est injoignable, ou il a refusé la requête."""


def _repond(delai: float = 1.0) -> bool:
    """Vrai si un serveur écoute déjà sur URL."""
    try:
        with urllib.request.urlopen(URL + "/health", timeout=delai) as r:
            return r.status == 200
    except Exception:
        return False


def demarrer_serveur(attente: int = 180) -> None:
    """Lance llama-server s'il ne tourne pas déjà. Ne fait rien au deuxième appel."""
    global _serveur
    if _repond():
        return
    commande = [
        os.environ["LLAMA_SERVER_EXE"], "-m", os.environ["OLALA_GGUF"],
        "--jinja",                                   # le gabarit de conversation du modèle
        "-fa", "1", "-nr", "-ctk", "q8_0", "-ctv", "q8_0",  # réglages imposés sur processeur
        "-t", os.environ.get("THREADS", "8"),        # au plus le nombre de coeurs physiques
        "-c", os.environ.get("OLALA_CTX", "8192"), "-np", "1",
        "--port", URL.rsplit(":", 1)[-1],
    ]
    journal = open(JOURNAL, "w", encoding="utf-8")
    _serveur = subprocess.Popen(commande, stdout=journal, stderr=subprocess.STDOUT)
    limite = time.perf_counter() + attente
    while time.perf_counter() < limite:
        if _repond():
            return
        if _serveur.poll() is not None:
            raise OlalaErreur(f"le serveur s'est arrêté. Fin de {JOURNAL.name} :\n{_fin_journal()}")
        time.sleep(0.5)
    raise OlalaErreur(f"pas de réponse après {attente} s. Fin de {JOURNAL.name} :\n{_fin_journal()}")


def arreter_serveur() -> None:
    """Arrête le serveur lancé depuis ce module."""
    global _serveur
    if _serveur is not None and _serveur.poll() is None:
        _serveur.terminate()
        _serveur.wait(timeout=30)
    elif _repond():
        # serveur lancé hors de ce processus : on ne le tue pas, on oublie juste notre trace
        print(f"[olala] un serveur répond toujours sur {URL}, arrêtez-le à la main si besoin",
              file=sys.stderr)
    _serveur = None


def _fin_journal(lignes: int = 15) -> str:
    """Les dernières lignes du journal du serveur, pour ne pas masquer ses erreurs."""
    if not JOURNAL.exists():
        return "(pas de journal)"
    return "\n".join(JOURNAL.read_text(encoding="utf-8", errors="replace").splitlines()[-lignes:])


def classer_olala(texte: str, consigne: str, n_max: int = 160,
                  temperature: float = 0.0) -> tuple[dict, float]:
    """Classe un avis. Renvoie (réponse décodée, secondes). Réponse vide si le JSON est illisible.

    La température vaut 0 par défaut : à 0.8, la valeur de la fiche, le même avis et la même
    consigne donnent des réponses différentes d'un appel à l'autre, et comparer deux versions
    de consigne revient alors à mesurer du bruit autant que leur effet.
    """
    try:
        return _appel(texte, consigne, n_max, temperature)
    except (ConnectionError, http.client.HTTPException, urllib.error.URLError) as e:
        # le serveur peut tomber au milieu d'un lot : on le relance plutôt que de perdre le lot
        print(f"[olala] connexion perdue ({e}), redémarrage du serveur", file=sys.stderr)
        arreter_serveur()
        demarrer_serveur()
        return _appel(texte, consigne, n_max, temperature)


def _appel(texte: str, consigne: str, n_max: int, temperature: float) -> tuple[dict, float]:
    """Un aller-retour avec le serveur, sans reprise."""
    demarrer_serveur()
    corps = json.dumps({
        "messages": [{"role": "system", "content": consigne},
                     {"role": "user", "content": "Avis : " + texte}],
        # la sortie doit respecter le schéma, contrainte appliquée au canal final
        "response_format": {"type": "json_schema",
                            "json_schema": {"name": "avis", "schema": SCHEMA, "strict": True}},
        "reasoning_effort": "disabled",              # un seul tour, sans raisonnement
        # la fiche conseille 0.8, mais deux versions de consigne ne seraient plus comparables
        "temperature": temperature,
        "top_p": 0.9, "top_k": 40,                   # sans effet tant que la température vaut 0
        "max_tokens": n_max,
    }).encode("utf-8")
    requete = urllib.request.Request(URL + "/v1/chat/completions", data=corps,
                                     headers={"Content-Type": "application/json"})
    debut = time.perf_counter()
    try:
        with urllib.request.urlopen(requete, timeout=300) as r:
            reponse = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")[:500]
        raise OlalaErreur(f"le serveur a refusé la requête ({e.code}) : {detail}") from e
    secondes = time.perf_counter() - debut
    contenu = reponse["choices"][0]["message"].get("content") or ""
    try:
        return json.loads(contenu), secondes
    except json.JSONDecodeError:
        # ne jamais renvoyer un dictionnaire vide en silence
        print(f"[olala] réponse illisible : {contenu[:200]!r}", file=sys.stderr)
        return {}, secondes
