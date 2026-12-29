"""La base de données : SQLite, un simple fichier (boutique.db) créé au premier lancement."""
import random
import sqlite3
from pathlib import Path

FICHIER = Path(__file__).parent / "boutique.db"
CATEGORIES = ["informatique", "maison", "sport", "livres"]
NB_PRODUITS = 2_000
NB_AVIS = 200_000


def connexion():
    return sqlite3.connect(FICHIER)


def creer_base():
    """Crée 2 000 produits et 200 000 avis de clients, une seule fois."""
    if FICHIER.exists():
        return
    print("Création de la base, quelques secondes...")
    hasard = random.Random(1)   # toujours les mêmes données
    provisoire = FICHIER.with_suffix(".tmp")
    provisoire.unlink(missing_ok=True)
    db = sqlite3.connect(provisoire)
    db.execute("CREATE TABLE produits (id INTEGER PRIMARY KEY, nom TEXT, categorie TEXT, prix REAL)")
    db.execute("CREATE TABLE avis (id INTEGER PRIMARY KEY, produit_id INTEGER, note INTEGER)")
    db.executemany(
        "INSERT INTO produits VALUES (?, ?, ?, ?)",
        [(i, f"Produit {i}", hasard.choice(CATEGORIES), hasard.randint(50, 5000))
         for i in range(1, NB_PRODUITS + 1)])
    db.executemany(
        "INSERT INTO avis (produit_id, note) VALUES (?, ?)",
        [(hasard.randint(1, NB_PRODUITS), hasard.randint(1, 5)) for _ in range(NB_AVIS)])
    db.execute("CREATE INDEX avis_produit ON avis (produit_id, note)")
    db.commit()
    db.close()
    provisoire.rename(FICHIER)


def lire_produits(categorie):
    """Les 20 produits les mieux notés. La base doit calculer la moyenne de tous les avis."""
    db = connexion()
    try:
        lignes = db.execute(
            """SELECT p.id, p.nom, p.categorie, p.prix,
                      ROUND(AVG(a.note), 2) AS note, COUNT(*) AS nb_avis
               FROM produits p JOIN avis a ON a.produit_id = p.id
               WHERE ? = 'toutes' OR p.categorie = ?
               GROUP BY p.id
               ORDER BY note DESC, nb_avis DESC, p.id
               LIMIT 20""", (categorie, categorie)).fetchall()
    finally:
        db.close()
    noms = ["id", "nom", "categorie", "prix", "note", "nb_avis"]
    return [dict(zip(noms, ligne)) for ligne in lignes]


def changer_prix(produit_id, prix):
    """Change le prix et renvoie la catégorie du produit, ou None s'il n'existe pas."""
    db = connexion()
    try:
        db.execute("UPDATE produits SET prix = ? WHERE id = ?", (prix, produit_id))
        db.commit()
        ligne = db.execute("SELECT categorie FROM produits WHERE id = ?", (produit_id,)).fetchone()
    finally:
        db.close()
    return ligne[0] if ligne else None
