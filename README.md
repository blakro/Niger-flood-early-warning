# Système d'alerte précoce aux inondations — Niger

Chaîne d'analyse de données de bout en bout pour **anticiper et prioriser les zones à risque d'inondation au Niger**, à partir de données climatiques ouvertes (pluviométrie, végétation NDVI, points chauds ASAP, FloodScan) et des impacts humanitaires recensés par OCHA.

Le projet produit un **score de risque composite par département** et un **dispositif de déclenchement d'alerte** exploitable par les acteurs nationaux et humanitaires.

## Contexte

La saison des pluies 2025 a provoqué des inondations meurtrières au Niger. Ce projet reconstitue, à partir de séries historiques (1981–2026), un cadre analytique permettant de :

- caractériser une saison à risque (pluviométrie > 115–120 % de la normale) ;
- identifier les départements les plus exposés en croisant aléa climatique et vulnérabilité ;
- hiérarchiser les interventions via un score composite et des niveaux d'alerte.

## Pipeline

| Étape | Fichier | Description |
|-------|---------|-------------|
| 1. Exploration & modélisation | [`01_eda_alerte_precoce_niger.ipynb`](01_eda_alerte_precoce_niger.ipynb) | Nettoyage, agrégation dékadaire, calcul des scores de risque, génération de la base SQLite |
| 2. Requêtes opérationnelles | [`02_requetes_alerte_niger.sql`](02_requetes_alerte_niger.sql) | Requêtes SQL (tableau de bord alerte, déclencheur temporel, périodes de retour) |
| 3. Tableau de bord | [`03_dashboard_alerte_niger.html`](03_dashboard_alerte_niger.html) | Dashboard interactif autonome |
| 4. Rapport métier | [`04_business_report_alerte_niger.pdf`](04_business_report_alerte_niger.pdf) | Synthèse et recommandations pour décideurs |

## Données

| Fichier | Source / contenu |
|---------|------------------|
| `ner-rainfall-subnat-full.csv` / `-5ytd.csv` | Pluviométrie dékadaire par département (adm2), 1981–2026 |
| `ner-ndvi-subnat-full.csv` / `-5ytd.csv` | Indice de végétation NDVI dékadaire, 2002–2026 |
| `asap-hotspots-monthly.csv` | Points chauds agricoles ASAP (JRC) |
| `floodscan_readme.xlsx` | Données d'étendue des inondations FloodScan |
| `ner-situation-desagregee-au-29-septembre-2025.csv` | Impacts humanitaires désagrégés (OCHA, 29/09/2025) |
| `risque_departements_2025.csv` | **Sortie** : scores de risque et niveaux d'alerte par département |
| `niger_alerte.db` | Base SQLite consolidée (générée par le notebook) |

## Résultat clé

Un score composite par département combinant **exposition à l'aléa** (intensité et anomalie pluviométrique, percentile historique) et **vulnérabilité observée** (sinistres, dégâts), traduit en niveaux : *Alerte maximale*, *Alerte*, etc.

## Stack

Python (pandas, numpy, matplotlib), SQLite, HTML/JS pour la visualisation.

## Reproduire

```bash
# 1. Exécuter le notebook pour régénérer niger_alerte.db et risque_departements_2025.csv
jupyter notebook 01_eda_alerte_precoce_niger.ipynb

# 2. Interroger la base
sqlite3 niger_alerte.db < 02_requetes_alerte_niger.sql

# 3. Ouvrir le dashboard
# 03_dashboard_alerte_niger.html dans un navigateur
```

## Avertissement

Projet analytique à visée démonstrative, réalisé à partir de données ouvertes. Les scores ne remplacent pas les dispositifs officiels d'alerte. Les données d'impact reflètent la situation OCHA au 29 septembre 2025.
