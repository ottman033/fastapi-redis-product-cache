"""L'application FastAPI. À COMPLÉTER : exercice 4. Lancer : python -m uvicorn main:app --reload"""
import statistics
import time
from contextlib import asynccontextmanager
from enum import Enum
from pathlib import Path

import redis
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

import base
import cache


class Categorie(str, Enum):   # les seules catégories acceptées
    toutes = "toutes"
    informatique = "informatique"
    maison = "maison"
    sport = "sport"
    livres = "livres"


class NouveauPrix(BaseModel):
    prix: float = Field(gt=0, le=1_000_000)


@asynccontextmanager
async def demarrage(app):
    base.creer_base()
    yield


app = FastAPI(title="TP Produits avec Redis", lifespan=demarrage)


def lire_sans_redis(categorie):
    return base.lire_produits(categorie), "base"


def repondre(fonction, categorie):
    """Appelle la fonction de lecture, mesure sa durée et prépare la réponse."""
    debut = time.perf_counter()
    produits, source = fonction(categorie.value)
    ms = (time.perf_counter() - debut) * 1000
    return {"source": source, "temps_ms": round(ms, 2), "produits": produits}


# Modèle : cette adresse lit toujours la base
@app.get("/produits/sans-redis")
def produits_sans_redis(categorie: Categorie = Categorie.toutes):
    return repondre(lire_sans_redis, categorie)


# Exercice 4 : créer l'adresse /produits/avec-redis, sur le modèle ci-dessus
@app.get("/produits/avec-redis")
def produits_avec_redis(categorie: Categorie = Categorie.toutes):
    return repondre(cache.lire_avec_redis, categorie)


# ----------------------------------------------------------------------------
# La suite est fournie : ne pas la modifier.

@app.get("/", include_in_schema=False)
def page():
    return FileResponse(Path(__file__).parent / "static" / "index.html")


@app.exception_handler(redis.ConnectionError)
def redis_absent(requete, erreur):
    return JSONResponse({"detail": "Redis ne répond pas. L'avez-vous démarré ?"}, 503)


@app.put("/produits/{produit_id}/prix")
def modifier_prix(produit_id: int, nouveau: NouveauPrix):
    categorie = base.changer_prix(produit_id, nouveau.prix)
    if categorie is None:
        raise HTTPException(404, "Produit inconnu")
    cache.supprimer_copies(categorie)   # exercice 5
    return {"id": produit_id, "prix": nouveau.prix}


@app.post("/cache/vider")
def vider_cache():
    cache.r.delete(*["produits:" + c.value for c in Categorie])
    return {"message": "Cache vidé"}


@app.get("/mesure")
def mesurer(essais: int = Query(30, ge=5, le=200), categorie: Categorie = Categorie.toutes):
    """Lit la même liste plusieurs fois, sans Redis puis avec Redis."""
    vider_cache()
    sans = [repondre(lire_sans_redis, categorie)["temps_ms"] for _ in range(essais)]
    premiere = repondre(cache.lire_avec_redis, categorie)["temps_ms"]
    suivantes = [repondre(cache.lire_avec_redis, categorie) for _ in range(essais)]
    avec = [x["temps_ms"] for x in suivantes if x["source"] == "redis"]
    if not avec:
        raise HTTPException(409, "Aucune réponse n'est venue de Redis : terminez les exercices 2 et 3.")
    a, b = statistics.median(sans), statistics.median(avec)
    return {"essais": essais, "sans_redis": {"mediane_ms": a},
            "premiere_lecture_avec_redis_ms": premiere, "avec_redis": {"mediane_ms": b},
            "fois_plus_rapide": round(a / max(b, 0.01), 1)}
