# pip install pandas
import os
import pandas as pd

base = os.path.dirname(os.path.abspath(__file__))
dossier_sortie = os.path.join(base, "resultats")


df = pd.read_csv(os.path.join(dossier_sortie, "etablissements_idf.csv"),
                 sep=";", encoding="utf-8-sig", dtype=str)
print("Taille :", df.shape)
print("Colonnes :", list(df.columns))

secteurs = {
    "58.2": "Édition de logiciels et jeux",
    "61": "Télécommunications",
    "62": "Informatique (programmation, conseil)",
    "63": "Infrastructure, données, hébergement",
    "64": "Banque et finance",
    "65": "Assurance",
    "66": "Auxiliaires finance et assurance",
    "35": "Énergie",
    "86": "Santé",
    "21": "Pharmacie",
    "72": "Recherche et développement",
    "69": "Juridique, comptable, audit",
    "70": "Sièges sociaux et conseil de gestion",
    "73": "Publicité et études de marché",
}
exclure = ("64.20", "64.21") #holdings passives, source (jurixa.fr)

df["code_naf"] = df["activitePrincipaleNAF25Etablissement"].fillna(
    df["activitePrincipaleEtablissement"])
print(df["code_naf"].str[:2].value_counts().head(30))
print("Exemples de codes :", list(df["code_naf"].dropna().unique()[:5])) #verifier les codes NAF pour rencentre les recherches dans les bons secteurs


colonnes_noms_possibles = ["sigleUniteLegale",
                           "denominationUsuelle1UniteLegale",
                           "denominationUsuelle2UniteLegale",
                           "denominationUsuelle3UniteLegale",
                           "enseigne1Etablissement", "enseigne2Etablissement",
                           "enseigne3Etablissement", "denominationUsuelleEtablissement"]

colonnes_noms = [c for c in colonnes_noms_possibles if c in df.columns]
print("Colonnes de noms utilisées :", colonnes_noms)


for c in colonnes_noms:
    df[c] = df[c].str.strip()
    df[c] = df[c].replace(["", "[ND]"], pd.NA)

df["secteur"] = pd.NA
for prefixe in secteurs:
    df.loc[df["code_naf"].str.startswith(prefixe, na=False), "secteur"] = secteurs[prefixe]
df.loc[df["code_naf"].str.startswith(exclure, na=False), "secteur"] = pd.NA
df = df[df["secteur"].notna()].copy()

# True si AU MOINS UNE des colonnes de noms contient quelque chose
df["a_un_nom"] = df[colonnes_noms].notna().any(axis=1)

regles = {}
for c in ["denominationUniteLegale", "categorieJuridiqueUniteLegale",
          "trancheEffectifsUniteLegale", "secteur", "code_naf"] + colonnes_noms:
    regles[c] = "first"
regles["siret"] = "count"
regles["libelleCommuneEtablissement"] = lambda x: " | ".join(sorted(set(x.dropna())))
regles["a_un_nom"] = "max"

entreprises = (df.groupby("siren").agg(regles)
                 .rename(columns={"siret": "nb_etablissements_idf",
                                  "libelleCommuneEtablissement": "communes"})
                 .reset_index())


avec_nom = (entreprises[entreprises["a_un_nom"]]
            .drop(columns="a_un_nom")
            .sort_values(["secteur", "trancheEffectifsUniteLegale"], ascending=False))

sans_nom = (entreprises[~entreprises["a_un_nom"]]
            [["secteur", "code_naf", "siren", "denominationUniteLegale",
              "categorieJuridiqueUniteLegale", "trancheEffectifsUniteLegale",
              "nb_etablissements_idf", "communes"]]
            .sort_values(["secteur", "trancheEffectifsUniteLegale"],
                         ascending=[True, False]))

print("Entreprises en tout :", len(entreprises))
print("Avec un nom de marque :", len(avec_nom))
print("Sans nom de marque :", len(sans_nom))


avec_nom.to_csv(os.path.join(dossier_sortie, "entreprises_avec_nom_de_marque.csv"),
                index=False, sep=";", encoding="utf-8-sig")
sans_nom.to_csv(os.path.join(dossier_sortie, "entreprises_sans_nom_de_marque.csv"),
                index=False, sep=";", encoding="utf-8-sig")