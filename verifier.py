"""Vérifie les exercices 1 à 5. Lancer : python verifier.py"""
import sys

import redis
from fastapi.testclient import TestClient

import base
import cache
import main

# On travaille dans la base Redis numéro 15, vidée à chaque essai.
cache.r = redis.Redis(host="127.0.0.1", port=6379, db=15, decode_responses=True)
LISTE = [{"id": 1, "nom": "Clavier", "prix": 200}]
lectures = 0   # nombre de fois où la base SQLite est lue
vraie_lecture = base.lire_produits


def lecture_comptee(categorie):
    global lectures
    lectures += 1
    return vraie_lecture(categorie)


base.lire_produits = lecture_comptee


def ex2(site):
    cache.garder_copie("produits:test", LISTE)
    if not cache.r.exists("produits:test"):
        return "garder_copie ne range rien dans Redis"
    if not 0 < cache.r.ttl("produits:test") <= 60:
        return "la copie doit être effacée après 60 secondes (ex=...)"
    if cache.lire_copie("produits:test") != LISTE:
        return "lire_copie ne redonne pas la même liste"
    if cache.lire_copie("produits:absente") is not None:
        return "lire_copie doit renvoyer None si la clé n'existe pas"


def ex3(site):
    global lectures
    lectures = 0
    premier, source1 = cache.lire_avec_redis("sport")
    second, source2 = cache.lire_avec_redis("sport")
    if source1 != "base" or source2 != "redis":
        return f"sources attendues : base puis redis. Obtenu : {source1} puis {source2}"
    if lectures != 1:
        return f"la base doit être lue 1 fois, elle l'a été {lectures} fois"
    if premier != second or premier != vraie_lecture("sport"):
        return "les produits renvoyés ne sont pas les bons"
    if not cache.r.exists("produits:sport"):
        return "la clé doit s'appeler produits:sport"


def ex4(site):
    reponse = site.get("/produits/avec-redis?categorie=livres")
    if reponse.status_code == 404:
        return "l'adresse /produits/avec-redis n'existe pas"
    if reponse.status_code != 200:
        return f"l'adresse répond avec l'erreur {reponse.status_code}"
    site.get("/produits/avec-redis?categorie=livres")
    if not cache.r.exists("produits:livres"):
        return "l'adresse doit utiliser cache.lire_avec_redis"


def ex5(site):
    for cle in ("toutes", "sport", "livres"):
        cache.r.set("produits:" + cle, "[]")
    cache.supprimer_copies("sport")
    if cache.r.exists("produits:sport"):
        return "la copie de la catégorie est toujours là"
    if cache.r.exists("produits:toutes"):
        return "la copie produits:toutes est toujours là"
    if not cache.r.exists("produits:livres"):
        return "il ne faut pas supprimer les autres catégories"


try:
    cache.r.ping()
except redis.ConnectionError:
    sys.exit("Exercice 1 : à revoir. Redis ne répond pas. L'avez-vous démarré ?")
print("Exercice 1 : RÉUSSI")
with TestClient(main.app) as site:
    for numero, test in enumerate([ex2, ex3, ex4, ex5], 2):
        cache.r.flushdb()
        try:
            probleme = test(site)
        except Exception as erreur:
            probleme = f"{type(erreur).__name__} : {erreur}"
        print(f"Exercice {numero} : {'à revoir. ' + probleme if probleme else 'RÉUSSI'}")
cache.r.flushdb()
