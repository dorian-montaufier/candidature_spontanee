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

#les col de etab et ul sont print dans les tests.

#ne garde que les étabalissements qui emploient plus de 20 personnes, je suis moins
#convaincu que des structures de moins de 20 embauchent en alternance
#je dois admettre ne pas être certain sur cela cepedant.

#les tranches viennent de la numérotation de l'INSEE
tranches_gardees = ["12", "21", "22", "31", "32", "41", "42", "51", "52", "53"]

etab_1 = etab.filter(F.col("trancheEffectifsEtablissement").isin(tranches_gardees))
#tests ont été fait et ils permettent de compter tous les établissements ayant 20 employés ou plus


#en idf :
dept_idf = ["75", "77", "78", "91", "92", "93", "94", "95"]

etab_2 = etab_1.filter(F.substring("codePostalEtablissement", 1, 2).isin(dept_idf))
#tests ont été fait et ils permettent de compter tous les établissements ayant 20 employés ou plus en idf (45594)

ul = spark.read.csv(os.path.join(dossier, "StockUniteLegale_utf8.csv"),
                    header=True)

ul = ul.select("siren", "denominationUniteLegale", "categorieJuridiqueUniteLegale",
               "etatAdministratifUniteLegale", "categorieEntreprise",
               "trancheEffectifsUniteLegale") #toutes les colonnes ne me seront pas utiles

etab_3 = etab_2.join(ul, on="siren", how="left")

"""
+--------------+-----+                                                          
|cj_1er_chiffre|count|
+--------------+-----+
|             1|   51|
|             2|   14|
|             3|  483|
|             4|  270|
|             5|33169|
|             6|  457|
|             7| 5912|
|             8|  351|
|             9| 4887|
+--------------+-----+

+------------------------------+-----+                                          
|etatAdministratifEtablissement|count|
+------------------------------+-----+
|                             F| 4501|
|                             A|41093|
+------------------------------+-----+

+----------------------------+-----+                                            
|etatAdministratifUniteLegale|count|
+----------------------------+-----+
|                           C|  819|
|                           A|44775|
+----------------------------+-----+    
"""
etab_4 = (etab_3
          .filter(~F.col("categorieJuridiqueUniteLegale").startswith("1")) #retire les entrepreuneurs individuels ; peu probable qu'ils recrutent
          .filter(~F.col("categorieJuridiqueUniteLegale").startswith("7")) #retire les Personne morale et organisme soumis au droit administratif (administration ou collectivités)
          .filter(~F.col("categorieJuridiqueUniteLegale").startswith("8")) #retire les Organisme privé spécialisé (syndicat des salariés par exemple)
          .filter(~F.col("categorieJuridiqueUniteLegale").startswith("9"))) #retire les groupement de droit privé (9230 : association reconnue d'utilité publique)

etab_5 = (etab_4
          .filter(F.col("etatAdministratifEtablissement") == "A") #si l'établissement est actif
          .filter(F.col("etatAdministratifUniteLegale") == "A")) #si l'unité légale est active

#30248 enterprises actives après filtre.
etab_5.show(10, truncate=False)

os.makedirs(dossier_sortie, exist_ok=True)
etab_5.toPandas().to_csv(os.path.join(dossier_sortie, "etablissements_idf.csv"),
                         index=False, sep=";", encoding="utf-8-sig")


spark.stop()