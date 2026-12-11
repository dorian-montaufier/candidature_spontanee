# pip install pandas requests
import os
import re
import time
import requests
import pandas as pd
from urllib.parse import quote_plus

URL_SEARX = "http://localhost:8080/search"
PAUSE = 2          # secondes entre deux requêtes (on ne mitraille pas les sites)
LIMITE = None      # mettre 10 pour un test, None pour tout traiter

base = os.path.dirname(os.path.abspath(__file__))
dossier = os.path.join(base, "resultats")
fichier_entree = os.path.join(dossier, "projets_data_ia.csv")
fichier_sortie = os.path.join(dossier, "pistes_et_adresses.csv")

#mots qui indiquent une page de recrutement
mots_recrutement = ["carriere", "carrière", "career", "jobs", "recrut", "emploi",
                    "alternance", "rejoindre", "welcometothejungle"]

#adresses "de fonction" : celles qui commencent par ces mots
debuts_ok = ["recrutement", "recrutements", "recruitment", "recruiting", "rh", "hr",
             "jobs", "job", "careers", "carrieres", "candidature", "candidatures",
             "alternance", "alternances", "emploi", "talent", "talents", "stage", "stages"]

#sites d'offres ou de réseaux : leurs adresses ne sont pas celles de l'entreprise
sites_a_ignorer = ["linkedin.com", "indeed.", "welcometothejungle.com", "glassdoor.",
                   "francetravail.fr", "pole-emploi.fr", "jobteaser.com", "hellowork.com",
                   "apec.fr", "wikipedia.org", "facebook.com", "monster."]

motif_email = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")

def est_generique(adresse):
    """Vrai si le début de l'adresse est un mot de fonction (recrutement, jobs...)."""
    debut = adresse.split("@")[0].lower()
    for mot in debuts_ok:
        if debut == mot or debut.startswith(mot + "-") or debut.startswith(mot + "."):
            return True
    return False

def lien_linkedin(recherche):
    """Fabrique un lien de recherche de personnes LinkedIn (à ouvrir vous-même)."""
    return "https://www.linkedin.com/search/results/people/?keywords=" + quote_plus(recherche)

#prend entreprises avec projets data/IA
df = pd.read_csv(fichier_entree, sep=";", encoding="utf-8-sig", dtype=str)
print("Entreprises dans le fichier :", len(df))

df = df[df["projets_data_ia"] == "oui"]
print("Avec projets data/IA :", len(df))

#éviter celles déjà faites
if os.path.exists(fichier_sortie):
    deja = pd.read_csv(fichier_sortie, sep=";", encoding="utf-8-sig", dtype=str)
    df = df[~df["entreprise"].isin(deja["entreprise"])]
    print("Restantes :", len(df))

if LIMITE:
    df = df.head(LIMITE)

#boucle
for i, (nom, type_ia) in enumerate(zip(df["entreprise"], df["data_ia"]), 1):
    print(f"[{i}/{len(df)}] {nom}")

    #chercher les pages de recrutement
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
    time.sleep(PAUSE)

    #lire ces pages (sauf sites d'offres) et relever les adresses génériques
    adresses = []
    source = ""
    for url in pages[:3]:
        if any(site in url for site in sites_a_ignorer):
            continue
        try:
            page = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=20)
            if page.status_code != 200 or "text/html" not in page.headers.get("Content-Type", ""):
                continue
            for adresse in motif_email.findall(page.text):
                if est_generique(adresse) and adresse.lower() not in adresses:
                    adresses.append(adresse.lower())
                    source = url
        except Exception as erreur:
            print("  page illisible :", erreur)
        time.sleep(PAUSE)

    #écrire la ligne tout de suite pour garder trace si plantage
    ligne = pd.DataFrame([{
        "entreprise": nom,
        "data_ia": type_ia,
        "pages_recrutement": " ; ".join(pages[:3]),
        "adresses_generiques": " ; ".join(adresses),
        "page_source_adresse": source,
        "linkedin_responsable_data": lien_linkedin(nom + " responsable data"),
        "linkedin_lead_ia": lien_linkedin(nom + " lead IA machine learning"),
        "linkedin_recrutement": lien_linkedin(nom + " talent acquisition recrutement"),
        "contact_1": "", "contact_2": "", "statut": "", "date_envoi": "", "notes": "",
    }])
    ligne.to_csv(fichier_sortie, mode="a", header=not os.path.exists(fichier_sortie),
                 index=False, sep=";", encoding="utf-8-sig")
    print("  ", adresses if adresses else "aucune adresse générique")

print("Terminé :", fichier_sortie)