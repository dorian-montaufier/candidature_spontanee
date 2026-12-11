# pip install pandas requests
import os
import time
import requests
import pandas as pd
from urllib.parse import quote_plus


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


URL_SEARX = "http://localhost:8080/search"
PAUSE = 2

base = os.path.dirname(os.path.abspath(__file__))
dossier = os.path.join(base, "resultats")
fichier_entree = os.path.join(dossier, "projets_data_ia.csv")
fichier_sortie = os.path.join(dossier, "pistes_candidature.csv")

# mots qui indiquent une page de recrutement
mots_recrutement = ["carriere", "carrière", "career", "jobs", "recrut", "emploi",
                    "alternance", "rejoindre", "welcometothejungle"]

def lien_linkedin(recherche):
    """Fabrique un lien de recherche de personnes LinkedIn"""
    return "https://www.linkedin.com/search/results/people/?keywords=" + quote_plus(recherche)

#reprends les entreprises avec un projet data ou ia
df = pd.read_csv(fichier_entree, sep=";", encoding="utf-8-sig", dtype=str)
df = df[df["projets_data_ia"] == "oui"]
print("Entreprises avec projets data/IA :", len(df))

#Eviter ceux déjà fait
if os.path.exists(fichier_sortie):
    deja = pd.read_csv(fichier_sortie, sep=";", encoding="utf-8-sig", dtype=str)
    df = df[~df["entreprise"].isin(deja["entreprise"])]
    print("Restantes :", len(df))

#
for i, (nom, type_ia) in enumerate(zip(df["entreprise"], df["data_ia"]), 1):
    print(f"[{i}/{len(df)}] {nom}")

    pages = []
    try:
        r = requests.get(URL_SEARX,
                         params={"q": nom + " recrutement alternance data",
                                 "format": "json", "language": "fr"},
                         timeout=60)
        r.raise_for_status()
        for x in r.json()["results"][:8]:
            url = x.get("url", "")
            titre = x.get("title", "")
            if any(m in (url + " " + titre).lower() for m in mots_recrutement):
                pages.append(url)
    except Exception as erreur:
        print("  recherche échouée :", erreur)

    ligne = pd.DataFrame([{
        "entreprise": nom,
        "data_ia": type_ia,
        "pages_recrutement": " ; ".join(pages[:3]),
        "linkedin_responsable_data": lien_linkedin(nom + " responsable data"),
        "linkedin_lead_ia": lien_linkedin(nom + " lead IA machine learning"),
        "linkedin_recrutement": lien_linkedin(nom + " talent acquisition recrutement"),
        "contact_1": "", "contact_2": "", "statut": "", "notes": "",
    }])
    ligne.to_csv(fichier_sortie, mode="a", header=not os.path.exists(fichier_sortie),
                 index=False, sep=";", encoding="utf-8-sig")
    time.sleep(PAUSE)

print("Terminé :", fichier_sortie)