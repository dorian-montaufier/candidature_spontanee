import os
from pyspark.sql import SparkSession, functions as F

base = os.path.dirname(os.path.abspath(__file__))
dossier = os.path.join(base, "data_stockfiles")
dossier_sortie = os.path.join(base, "resultats")  

spark = (SparkSession.builder
         .master("local[*]")
         .appName("sirene")
         .config("spark.driver.memory", "4g")
         .getOrCreate())

etab = spark.read.csv(
    os.path.join(dossier, "StockEtablissement_utf8.csv"),
    header=True,
)
ul = spark.read.csv(
    os.path.join(dossier, "StockUniteLegale_utf8.csv"),
    header=True,
)

print(etab.columns)
print(ul.columns)
etab.show(5, truncate=False)
import os
from pyspark.sql import SparkSession, functions as F

base = os.path.dirname(os.path.abspath(__file__))
dossier = os.path.join(base, "data_stockfiles")
dossier_sortie = os.path.join(base, "resultats")  

spark = (SparkSession.builder
         .master("local[*]")
         .appName("sirene")
         .config("spark.driver.memory", "4g")
         .getOrCreate())

etab = spark.read.csv(
    os.path.join(dossier, "StockEtablissement_utf8.csv"),
    header=True,
)
ul = spark.read.csv(
    os.path.join(dossier, "StockUniteLegale_utf8.csv"),
    header=True,
)

"""
print(etab.columns)
print(ul.columns)
etab.show(5, truncate=False)
"""
tranches_gardees = ["12", "21", "22", "31", "32", "41", "42", "51", "52", "53"]

etab_1 = etab.filter(F.col("trancheEffectifsEtablissement").isin(tranches_gardees))

# .cache() garde ce résultat (déjà bien plus petit) en mémoire, pour ne
# pas relire le gros CSV à chaque étape suivante.
etab_1 = etab_1.cache()
print("Étape 1 - établissements >= 20 salariés (France entière) :", etab_1.count())

dept_idf = ["75", "77", "78", "91", "92", "93", "94", "95"]

etab_2 = etab_1.filter(F.substring("codePostalEtablissement", 1, 2).isin(dept_idf))
print("Étape 2 - dont Île-de-France :", etab_2.count())


ul = spark.read.csv(os.path.join(dossier, "StockUniteLegale_utf8.csv"),
                    header=True)

ul = ul.select("siren", "denominationUniteLegale", "categorieJuridiqueUniteLegale",
               "etatAdministratifUniteLegale", "categorieEntreprise",
               "trancheEffectifsUniteLegale") #toutes les colonnes ne me seront pas utiles

etab_3 = etab_2.join(ul, on="siren", how="left")

etab_3.groupBy(F.substring("categorieJuridiqueUniteLegale", 1, 1).alias("cj_1er_chiffre")) \
      .count().orderBy("cj_1er_chiffre").show()
etab_3.groupBy("etatAdministratifEtablissement").count().show()
etab_3.groupBy("etatAdministratifUniteLegale").count().show()

etab_4 = (etab_3
          .filter(~F.col("categorieJuridiqueUniteLegale").startswith("1")) #retire les entrepreuneurs individuels ; peu probable qu'ils recrutent
          .filter(~F.col("categorieJuridiqueUniteLegale").startswith("7")) #retire les Personne morale et organisme soumis au droit administratif (administration ou collectivités)
          .filter(~F.col("categorieJuridiqueUniteLegale").startswith("8")) #retire les Organisme privé spécialisé (syndicat des salariés par exemple)
          .filter(~F.col("categorieJuridiqueUniteLegale").startswith("9"))) #retire les groupement de droit privé (9230 : association reconnue d'utilité publique)

etab_5 = (etab_4
          .filter(F.col("etatAdministratifEtablissement") == "A") #si l'établissement est actif
          .filter(F.col("etatAdministratifUniteLegale") == "A")) #si l'unité légale est active
print("Étape 5 - actifs :", etab_5.count())