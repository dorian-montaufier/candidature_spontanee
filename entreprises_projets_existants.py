# pip install pandas requests
import os
import json
import time
import requests
import pandas as pd

"""


IMPORTANT
POUR CETTE PARTIE, DOCKER EST NÉCESSAIRE
L'idée d'utiliser Docker ici c'est pour utilser searxng qui permettra de faire des recherches automatiques
Grâce à cela, on peut éviter toutes utilisations de tokens payant et cela ne coute qu'en energie et en temps.

une fois docker installé :

 1) executez : python -c "import secrets; print(secrets.token_hex(32))"
 2) remplacez le résultat dans "searxng-config/settings.yml" à l'endroit convenu 
 3) executez : docker run -d --name searxng -p 8080:8080 -v "${PWD}/searxng-config:/etc/searxng" -e SEARXNG_BASE_URL=http://localhost:8080/ --restart unless-stopped searxng/searxng


"""


MODELE = "gemma4:e4b"
URL_OLLAMA = "http://localhost:11434/api/chat"
URL_SEARX = "http://localhost:8080/search"

LIMITE = None            # nombre d'entreprises pour un test (None = toutes)
NB_RESULTATS = 5        # nombre de résultats de recherche donnés à l'IA
PAUSE_RECHERCHE = 2     # secondes entre deux recherches

base = os.path.dirname(os.path.abspath(__file__))
dossier = os.path.join(base, "resultats")
fichiers = ["entreprises_avec_nom_de_marque.csv"]
colonne_nom = "denominationUniteLegale"
fichier_sortie = os.path.join(dossier, "projets_data_ia.csv")

CONSIGNE = (
    "Tu reçois le nom d'une entreprise française et des extraits de résultats de recherche web. "
    "En te basant UNIQUEMENT sur ces extraits, indique si l'entreprise mène des projets "
    "de data (analyse de données, BI, big data, data engineering) "
    "et/ou d'IA (machine learning, IA générative, etc.). "
    "Réponds par un seul mot parmi : data, IA, data/IA, inconnu. "
    "Réponds data/IA si les extraits montrent les deux. "
    "Réponds inconnu si les extraits ne montrent ni l'un ni l'autre. N'invente rien."
)

#lecture dans la bdd
noms = []
for f in fichiers:
    tableau = pd.read_csv(os.path.join(dossier, f), sep=";", encoding="utf-8-sig", dtype=str)
    noms += list(tableau[colonne_nom].dropna())
noms = list(dict.fromkeys(n.strip() for n in noms if n.strip()))
print("Entreprises dans les fichiers :", len(noms))

# ---------- 2) SAUTER CELLES DÉJÀ FAITES ----------
if os.path.exists(fichier_sortie):
    deja = pd.read_csv(fichier_sortie, sep=";", encoding="utf-8-sig", dtype=str)
    noms = [n for n in noms if n not in set(deja["entreprise"])]
    print("Restantes :", len(noms))

if LIMITE:
    noms = noms[:LIMITE]

# ---------- 3) FONCTIONS ----------
def chercher(nom):
    """Cherche l'entreprise avec SearXNG. Renvoie une liste de (titre, url, extrait), ou None si erreur."""
    try:
        r = requests.get(URL_SEARX,
                         params={"q": nom + " data intelligence artificielle projets",
                                 "format": "json", "language": "fr"},
                         timeout=60)
        r.raise_for_status()
        resultats = r.json()["results"][:NB_RESULTATS]
    except Exception as erreur:
        print("  recherche échouée :", erreur)
        return None
    return [(x.get("title", ""), x.get("url", ""), x.get("content", "")) for x in resultats]

def demander(nom, extraits):
    """Envoie le nom et les extraits à Ollama. Renvoie son texte, ou None si ça échoue."""
    corps = {
        "model": MODELE,
        "messages": [{"role": "system", "content": CONSIGNE},
                     {"role": "user", "content": "Entreprise : " + nom + "\n\nExtraits :\n" + extraits}],
        "stream": False,
        "think": False,
        "options": {"temperature": 0, "num_ctx": 4096, "num_predict": 200},
    }
    for essai in range(3):
        try:
            reponse = requests.post(URL_OLLAMA, json=corps, timeout=300)
            if reponse.status_code != 200:
                print("  erreur", reponse.status_code, ":", reponse.text[:300])
                time.sleep(5)
                continue
            return reponse.json()["message"]["content"]
        except Exception as erreur:
            print("  essai", essai + 1, "échoué :", erreur)
            time.sleep(5)
    return None

types_valides = {"data": "data", "ia": "IA", "data/ia": "data/IA", "inconnu": "inconnu"}

def lire_reponse(texte):
    """Prend le premier mot de la réponse et le range dans un des 4 types."""
    mot = texte.strip().lower().replace(" / ", "/").split()[0].strip(".,;:!\"'")
    return types_valides[mot]

def ecrire(nom, type_ia, sources):
    projets = "non" if type_ia == "inconnu" else "oui"
    ligne = pd.DataFrame([{"entreprise": nom, "data_ia": type_ia,
                           "projets_data_ia": projets, "sources": sources}])
    ligne.to_csv(fichier_sortie, mode="a", header=not os.path.exists(fichier_sortie),
                 index=False, sep=";", encoding="utf-8-sig")

# ---------- 4) BOUCLE PRINCIPALE ----------
vides_de_suite = 0

for i, nom in enumerate(noms, 1):
    print(f"[{i}/{len(noms)}] {nom}")

    resultats = chercher(nom)
    time.sleep(PAUSE_RECHERCHE)
    if resultats is None:
        continue

    if len(resultats) == 0:
        vides_de_suite += 1
        ecrire(nom, "inconnu", "")
        if vides_de_suite >= 5:
            print("5 recherches vides de suite : SearXNG est peut-être bloqué. Arrêt.")
            break
        continue
    vides_de_suite = 0

    extraits = ""
    sources = []
    for n, (titre, url, extrait) in enumerate(resultats, 1):
        extraits += f"[{n}] {titre} ({url})\n{extrait}\n\n"
        sources.append(url)

    texte = demander(nom, extraits)
    if texte is None:
        continue

    try:
        type_ia = lire_reponse(texte)
    except Exception:
        print("  réponse illisible :", texte[:100])
        continue

    ecrire(nom, type_ia, " ; ".join(sources[:3]))
    print("  ", type_ia)

print("Terminé :", fichier_sortie)