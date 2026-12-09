# pip install pandas
import os
import pandas as pd

base = os.path.dirname(os.path.abspath(__file__))
dossier_sortie = os.path.join(base, "resultats")


df = pd.read_csv(os.path.join(dossier_sortie, "etablissements_idf.csv"),
                 sep=";", encoding="utf-8-sig", dtype=str)
print("Taille :", df.shape)
print("Colonnes :", list(df.columns))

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

# True si AU MOINS UNE des colonnes de noms contient quelque chose
df["a_un_nom"] = df[colonnes_noms].notna().any(axis=1)

regles = {}
for c in ["denominationUniteLegale", "categorieJuridiqueUniteLegale",
          "trancheEffectifsUniteLegale"] + colonnes_noms:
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
            .sort_values("trancheEffectifsUniteLegale", ascending=False))

sans_nom = (entreprises[~entreprises["a_un_nom"]]
            [["siren", "denominationUniteLegale", "categorieJuridiqueUniteLegale",
              "trancheEffectifsUniteLegale", "nb_etablissements_idf", "communes"]]
            .sort_values("trancheEffectifsUniteLegale", ascending=False))

print("Entreprises en tout :", len(entreprises))
print("Avec un nom de marque :", len(avec_nom))
print("Sans nom de marque :", len(sans_nom))


avec_nom.to_csv(os.path.join(dossier_sortie, "entreprises_avec_nom_de_marque.csv"),
                index=False, sep=";", encoding="utf-8-sig")
sans_nom.to_csv(os.path.join(dossier_sortie, "entreprises_sans_nom_de_marque.csv"),
                index=False, sep=";", encoding="utf-8-sig")