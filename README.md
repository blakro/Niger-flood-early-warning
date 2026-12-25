<h1 align="center">🌊 Système d'alerte précoce aux inondations — Niger</h1>

<p align="center">
  <em>Ce que la pluie permet d'anticiper, et ce qu'elle ne permet pas : 45 ans de données ouvertes face aux inondations de 2025.</em>
</p>

<p align="center">
  <img alt="License" src="https://img.shields.io/badge/License-MIT-green.svg">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white">
  <img alt="Jupyter" src="https://img.shields.io/badge/Jupyter-Notebook-F37626?logo=jupyter&logoColor=white">
  <img alt="SQLite" src="https://img.shields.io/badge/SQLite-DB-003B57?logo=sqlite&logoColor=white">
  <img alt="Statut" src="https://img.shields.io/badge/Statut-D%C3%A9monstrateur-blue">
</p>

<p align="center">
  <a href="https://blakro.github.io/Niger-flood-early-warning/"><strong>🔗 Voir le dashboard en ligne</strong></a>
</p>

<p align="center">
  <a href="https://blakro.github.io/Niger-flood-early-warning/">
    <img src="assets/dashboard-overview.png" alt="Dashboard : bilan 2025, pluies nationales depuis 1981, lien entre pluie et sinistrés, date à laquelle le signal devient fiable" width="100%">
  </a>
</p>

---

La saison des pluies 2025 a fait **473 734 personnes sinistrées** et **123 décès** au Niger (OCHA, 29/09/2025). Ce projet croise ce bilan avec 45 ans de pluies par département pour répondre à deux questions : la pluie annonce-t-elle **quelles années** seront graves, et **où** ?

## 🏆 Résultats clés

1. **La pluie nationale suit la gravité des années.** Sur les neuf saisons dont un bilan est publié (2017–2025), plus la saison est pluvieuse, plus il y a de sinistrés (corrélation de rang 0,88). 2024 (148 % de la normale, record en 45 ans) et 2020 (133 %) ont les deux bilans les plus lourds ; 2025 se classe 5ᵉ en pluie (119 %).
2. **Le signal arrive tard.** Il ne devient fiable que vers la fin août, quand 83 % de la pluie normale est déjà tombée. Il confirme une saison grave, il ne la prévoit pas avant les pluies.
3. **La pluie ne dit pas où tombent les dégâts.** En 2025, l'anomalie de pluie d'un département ne fait pas mieux que le hasard pour repérer les plus touchés (AUC de 0,41 à 0,45). Le nombre d'électeurs inscrits, pris comme approximation de la population, n'y suffit pas non plus (0,60, intervalle de 0,45 à 0,75).
4. **Les dégâts sont concentrés.** Dix départements réunissent 63 % des sinistrés. Guidan Roumdji (88 107) et la ville de Zinder (49 186) viennent en tête.

## 📊 Le dashboard

Une seule page HTML, sans connexion internet nécessaire : **[démo en ligne](https://blakro.github.io/Niger-flood-early-warning/)** ou [`03_dashboard_alerte_niger.html`](03_dashboard_alerte_niger.html). Filtres par région et par niveau, table triable.

![Départements les plus sinistrés, pluie et dégâts par département, sinistrés par région, effet du seuil d'alerte](assets/dashboard-charts.png)

![Table des départements classés par score](assets/dashboard-table.png)

## 🔧 Pipeline

| Étape | Fichier | Description |
|-------|---------|-------------|
| 1 · Analyse | [`01_eda_alerte_precoce_niger.ipynb`](01_eda_alerte_precoce_niger.ipynb) | Nettoyage, tests du signal de pluie, score, export de la table, de la base et des données du dashboard |
| 2 · Requêtes | [`02_requetes_alerte_niger.sql`](02_requetes_alerte_niger.sql) | 8 requêtes sur la base SQLite : priorités, classement des saisons, suivi tous les dix jours |
| 3 · Dashboard | [`03_dashboard_alerte_niger.html`](03_dashboard_alerte_niger.html) | Page interactive (Chart.js embarqué) |
| 4 · Rapport | [`04_business_report_alerte_niger.pdf`](04_business_report_alerte_niger.pdf) | Synthèse de 3 pages, écrite par [`05_generer_rapport.py`](05_generer_rapport.py) à partir de la base |

## 🧮 Le score par département

Le score est la moyenne géométrique de deux valeurs entre 0 et 100 :

- **la pluie** de juin à septembre 2025, située dans l'historique 1981–2025 du département (percentile) ;
- **l'impact observé** : le nombre de sinistrés 2025, sur une échelle logarithmique.

Sur les 57 départements du bilan OCHA, il en place 16 en **Alerte maximale**, 35 en **Alerte** et 6 en **Veille**. Un regroupement automatique (K-Means) y ajoute quatre profils, de A (prioritaire) à D (faible impact observé).

> ⚠️ **Ce score classe, il ne prédit pas.** Il contient déjà les sinistrés de 2025 : il sert à ordonner la réponse après coup. Pour en faire un outil d'alerte, il faudrait remplacer les sinistrés par une mesure d'exposition indépendante (population WorldPop, bâti en zone inondable), puis le tester sur une autre saison.

## 🗂️ Données

| Fichier | Contenu | Rôle |
|---------|---------|------|
| `ner-rainfall-subnat-full.csv` | Pluie tous les dix jours par département, 1981–2026 (CHIRPS/WFP) | signal de pluie |
| `ner-situation-desagregee-au-29-septembre-2025.csv` | Dégâts par département au 29/09/2025 (OCHA) | impact |
| `bilans_inondations_2017_2025.csv` | Sinistrés et décès par saison, avec la source de chaque chiffre | test du signal |
| `inscrits_2020_departements.csv` | Électeurs inscrits par département, tirés de [niger-2020-election-analysis](https://github.com/blakro/niger-2020-election-analysis) | approximation de la population |
| `ner-ndvi-subnat-full.csv` | Végétation (NDVI) tous les dix jours, 2002–2026 (MODIS/WFP) | requête SQL n° 6 seulement |
| `asap-hotspots-monthly.csv`, `floodscan_readme.xlsx`, fichiers `-5ytd` | Alertes agricoles ASAP ; étendue des eaux d'avril à juin 2026 ; extraits récents | fournis, non utilisés dans les résultats |
| `risque_departements_2025.csv`, `niger_alerte.db` | Table des scores et base SQLite | sorties du notebook |

**Précautions prises.** OCHA et le WFP n'écrivent pas les codes de la même façon (`NER…` / `NE…`). Cinq départements figurent sur deux lignes chez OCHA : elles sont additionnées. La ville de Zinder, la ville de Maradi et Bankilaré n'existent pas dans la nomenclature du WFP : elles gardent leurs sinistrés et reçoivent la pluie du département voisin.

**À savoir.** Les bilans nationaux de 2017 à 2024 viennent de sources différentes, arrêtées à des dates différentes. Seul leur classement est utilisé ; ils sont à recouper avant toute citation.

## ▶️ Reproduire

```bash
pip install -r requirements.txt

# 1. Régénérer la table, la base et les données du dashboard (environ 30 secondes)
jupyter nbconvert --to notebook --execute --inplace 01_eda_alerte_precoce_niger.ipynb

# 2. Régénérer le rapport PDF
python 05_generer_rapport.py

# 3. Vérifier que tous les fichiers disent la même chose
pytest

# 4. Interroger la base
sqlite3 niger_alerte.db < 02_requetes_alerte_niger.sql
```

Les tests recalculent les totaux depuis les fichiers d'origine et les comparent à la table, à la base, au dashboard et à ce README. GitHub les relance à chaque modification, après avoir réexécuté le notebook.

## 📝 Corrections de décembre 2026

La première version annonçait 424 244 sinistrés et 114 décès : trois zones, dont la ville de Zinder, avaient été écartées du calcul faute de code commun entre OCHA et le WFP. Elle présentait aussi la pluie comme un déclencheur validé, sur la base de deux saisons seulement, et l'exposition comme la cause démontrée des dégâts. Les chiffres et les conclusions ci-dessus remplacent cette version.

## 📄 Licence & avertissement

Distribué sous licence **MIT** — voir [`LICENSE`](LICENSE). Chart.js est embarqué sous sa propre licence MIT ([`vendor/chart.LICENSE.md`](vendor/chart.LICENSE.md)).

> ⚠️ Projet de démonstration réalisé à partir de données ouvertes. Il ne remplace pas les dispositifs officiels d'alerte.
