"""Simule plusieurs clients qui ouvrent la liste. L'application doit déjà tourner.

Exemple : python mesure.py --requetes 200 --clients 10
"""
import argparse
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import httpx


def tester(client, chemin, requetes, clients):
    def une_requete(_):
        debut = time.perf_counter()
        client.get(chemin).raise_for_status()
        return (time.perf_counter() - debut) * 1000
    debut = time.perf_counter()
    with ThreadPoolExecutor(clients) as equipe:
        temps = sorted(equipe.map(une_requete, range(requetes)))
    duree = time.perf_counter() - debut
    return statistics.median(temps), temps[int(len(temps) * 0.95)], requetes / duree


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--url", default="http://127.0.0.1:8000")
    a.add_argument("--requetes", type=int, default=200)
    a.add_argument("--clients", type=int, default=10)
    o = a.parse_args()
    if o.requetes < 1 or o.clients < 1:
        a.error("--requetes et --clients doivent être au moins 1")
    try:
        with httpx.Client(base_url=o.url, timeout=60) as c:
            c.post("/cache/vider").raise_for_status()
            sans = tester(c, "/produits/sans-redis", o.requetes, o.clients)
            if c.get("/produits/avec-redis").json()["source"] != "base":   # remplit le cache
                sys.exit("Redis ne répond pas correctement.")
            avec = tester(c, "/produits/avec-redis", o.requetes, o.clients)
    except httpx.HTTPStatusError as e:
        sys.exit(f"Erreur de l'application : {e.response.text}")
    except httpx.HTTPError:
        sys.exit("L'application ne répond pas. Lancez d'abord : uvicorn main:app")
    print(f"{o.requetes} requêtes, {o.clients} clients en même temps\n")
    print(f"{'':14}{'Temps médian':>15}{'95 % sous':>15}{'Requêtes/s':>13}")
    for nom, (med, p95, debit) in (("Sans Redis", sans), ("Avec Redis", avec)):
        print(f"{nom:14}{med:>12.1f} ms{p95:>12.1f} ms{debit:>13.0f}")
    print(f"\nAvec Redis, l'application sert {avec[2] / sans[2]:.1f} fois plus de requêtes par seconde.")


if __name__ == "__main__":
    main()
