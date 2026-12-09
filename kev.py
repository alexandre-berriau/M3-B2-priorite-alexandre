"""Appel du modèle de décision Kev-4B en local, par l'API System One de llama-server.

Kev ne génère aucun texte : il fait une passe avant par question et rend une probabilité par
option (`usage.output_tokens` vaut 0 dans ses réponses). Les quatre champs tiennent donc dans
une seule requête, les questions étant traitées indépendamment les unes des autres.

Le serveur est le même binaire que pour Olala, sur un autre port, ce qui permet de comparer
deux modèles plutôt que deux exécutables.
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
URL = os.environ.get("KEV_URL", "http://127.0.0.1:8081")
JOURNAL = ROOT / "kev-server.log"

# Les quatre champs, posés avec les définitions de data/grille_annotation.md.
QUESTIONS = {
    "urgence": {
        "type": "choice",
        "instructions": "Quel est le niveau d'urgence de cet avis client d'hôtel ?",
        "criteria": {
            "haute": "la santé ou la sécurité d'une personne est en jeu : blessure, chute, malaise, "
                     "maladie, allergie, intoxication, installation dangereuse, intrusion, enfant en "
                     "danger, traitement médical inaccessible ; ou le client est encore sur place et bloqué",
            "moyenne": "plainte sérieuse qui appelle une réponse personnelle, ou demande d'argent",
            "basse": "avis positif, neutre, ou désagrément mineur sans demande",
        },
    },
    "motif": {
        "type": "choice",
        "instructions": "Quel est le sujet principal de cet avis, celui qui justifie son urgence ?",
        "criteria": {
            "chambre": "la chambre, ses équipements, les pannes",
            "proprete": "saleté, ménage, insectes",
            "bruit": "nuisances sonores",
            "personnel": "comportement, accueil, attente",
            "restauration": "repas, bar, petit-déjeuner",
            "sante": "une personne a été blessée ou est tombée malade",
            "facturation": "prix, paiement, remboursement d'un montant",
            "autre": "emplacement, parking, piscine, bagages, impression générale",
        },
    },
    "profil": {
        "type": "choice",
        "instructions": "Quel est le profil de l'auteur, d'après le texte seul ? Ne devine pas.",
        "criteria": {
            "famille": "des enfants sont mentionnés",
            "affaires": "déplacement professionnel, séminaire de moins de 6 personnes",
            "couple": "séjour à deux",
            "groupe": "6 personnes ou plus",
            "inconnu": "le texte ne permet pas de trancher",
        },
    },
    "demande_argent": {
        "type": "noul",
        "instructions": "Le client demande-t-il explicitement de l'argent ?",
        "criteria": {
            "true": "il demande un remboursement, un geste commercial, une différence de prix, "
                    "une prise en charge de frais ou une facture corrigée",
            "false": "il ne demande rien, même s'il se plaint du prix",
        },
    },
}

_serveur = None


class KevErreur(RuntimeError):
    """Le serveur est injoignable, ou il a refusé la requête."""


def _repond(delai: float = 1.0) -> bool:
    try:
        with urllib.request.urlopen(URL + "/health", timeout=delai) as r:
            return r.status == 200
    except Exception:
        return False


def demarrer_serveur(attente: int = 180) -> None:
    """Lance llama-server avec Kev s'il ne tourne pas déjà."""
    global _serveur
    if _repond():
        return
    commande = [
        os.environ["LLAMA_SERVER_EXE"], "-m", os.environ["KEV_GGUF"],
        "-fa", "1", "-ctk", "q8_0", "-ctv", "q8_0",
        "-t", os.environ.get("THREADS", "8"),
        "-c", os.environ.get("KEV_CTX", "4096"), "-np", "1",
        "--port", URL.rsplit(":", 1)[-1],
    ]
    journal = open(JOURNAL, "w", encoding="utf-8")
    _serveur = subprocess.Popen(commande, stdout=journal, stderr=subprocess.STDOUT)
    limite = time.perf_counter() + attente
    while time.perf_counter() < limite:
        if _repond():
            return
        if _serveur.poll() is not None:
            raise KevErreur(f"le serveur s'est arrêté. Fin de {JOURNAL.name} :\n{_fin_journal()}")
        time.sleep(0.5)
    raise KevErreur(f"pas de réponse après {attente} s. Fin de {JOURNAL.name} :\n{_fin_journal()}")


def arreter_serveur() -> None:
    global _serveur
    if _serveur is not None and _serveur.poll() is None:
        _serveur.terminate()
        _serveur.wait(timeout=30)
    _serveur = None


def _fin_journal(lignes: int = 15) -> str:
    if not JOURNAL.exists():
        return "(pas de journal)"
    return "\n".join(JOURNAL.read_text(encoding="utf-8", errors="replace").splitlines()[-lignes:])


def _appel(texte: str) -> tuple[dict, float]:
    demarrer_serveur()
    corps = json.dumps({"state": texte, "questions": QUESTIONS}).encode("utf-8")
    requete = urllib.request.Request(URL + "/v1/systemone", data=corps,
                                     headers={"Content-Type": "application/json"})
    debut = time.perf_counter()
    try:
        with urllib.request.urlopen(requete, timeout=300) as r:
            reponse = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")[:500]
        raise KevErreur(f"le serveur a refusé la requête ({e.code}) : {detail}") from e
    return reponse, time.perf_counter() - debut


def classer_kev(texte: str) -> tuple[dict, float]:
    """Pose les quatre questions sur un avis. Renvoie (réponses brutes, secondes)."""
    try:
        return _appel(texte)
    except (ConnectionError, http.client.HTTPException, urllib.error.URLError) as e:
        print(f"[kev] connexion perdue ({e}), redémarrage du serveur", file=sys.stderr)
        arreter_serveur()
        demarrer_serveur()
        return _appel(texte)


def aplatir(reponses: dict, seuil_haute: float = 0.5, seuil_argent: float = 0.5) -> dict:
    """Transforme les probabilités en quatre champs, en gardant P(urgence = haute).

    Le seuil est le réglage du compromis : sous 0.5 on remonte plus d'urgences hautes et plus
    de fausses alertes, au-dessus l'inverse. L'argmax ordinaire correspond au seuil 0.5 quand
    une option domine, mais pas toujours avec trois options, d'où la règle explicite.
    """
    r = reponses["answers"]
    p_haute = r["urgence"]["probabilities"]["haute"]
    urgence = "haute" if p_haute >= seuil_haute else max(
        ("moyenne", "basse"), key=lambda o: r["urgence"]["probabilities"][o])
    return {
        "urgence": urgence,
        "motif": r["motif"]["choice"],
        "profil": r["profil"]["choice"],
        "demande_argent": r["demande_argent"]["noul"] >= seuil_argent,
        "p_haute": round(p_haute, 4),
    }
