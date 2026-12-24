"""Les livrables disent-ils tous la même chose que les données sources ?

Les totaux sont recalculés ici directement depuis les fichiers WFP et OCHA, sans
passer par le notebook, puis comparés à la table, à la base, au tableau de bord
et au README.
"""
import json
import re
import sqlite3
from pathlib import Path

import pandas as pd
import pytest

RACINE = Path(__file__).resolve().parent.parent
VOISINES = {'NE007011': 'NE007007', 'NE004007': 'NE004006', 'NE006005': 'NE006011'}


@pytest.fixture(scope='module')
def ocha():
    d = pd.read_csv(RACINE / 'ner-situation-desagregee-au-29-septembre-2025.csv', encoding='cp1252')
    d.columns = d.columns.str.strip()
    d['pcode'] = d['Pcode2'].str.replace('NER', 'NE')
    d['deces'] = d[[c for c in d.columns if 'Pertes en vie' in c]].sum(axis=1)
    return d


@pytest.fixture(scope='module')
def risque():
    return pd.read_csv(RACINE / 'risque_departements_2025.csv')


@pytest.fixture(scope='module')
def tableau_de_bord():
    page = (RACINE / '03_dashboard_alerte_niger.html').read_text(encoding='utf-8')
    return page, json.loads(re.search(r'const DATA = (\{.*?\});\n', page, re.S).group(1))


@pytest.fixture(scope='module')
def base():
    con = sqlite3.connect(RACINE / 'niger_alerte.db')
    yield con
    con.close()


def test_aucun_sinistre_perdu(ocha, risque):
    assert risque['sinistres'].sum() == ocha['Personnes sinistrées'].sum() == 473_734
    assert risque['deces'].sum() == ocha['deces'].sum() == 123
    assert risque['maisons'].sum() == ocha['Maisons effondrées'].sum()


def test_une_ligne_par_departement(ocha, risque):
    assert risque['pcode'].is_unique
    assert set(risque['pcode']) == set(ocha['pcode'])
    attendu = ocha.groupby('pcode')['Personnes sinistrées'].sum()
    assert (risque.set_index('pcode')['sinistres'] == attendu.reindex(risque['pcode'])).all()


def test_les_trois_zones_absentes_du_wfp_ont_la_pluie_voisine(risque):
    r = risque.set_index('pcode')
    for zone, voisin in VOISINES.items():
        assert r.loc[zone, 'pcode_pluie'] == voisin
        if voisin in r.index:
            assert r.loc[zone, 'pluie_pct_normale'] == r.loc[voisin, 'pluie_pct_normale']
    autres = risque[~risque['pcode'].isin(VOISINES)]
    assert (autres['pcode'] == autres['pcode_pluie']).all()


def test_score_et_niveaux(risque):
    score = (risque['pluie_percentile_hist'] * risque['score_exposition']) ** 0.5
    assert (score - risque['score_composite']).abs().max() < 0.02
    niveau = pd.cut(risque['score_composite'], [-1, 65, 83, 101], labels=['Veille', 'Alerte', 'Alerte maximale'])
    assert (niveau.astype(str) == risque['niveau_alerte']).all()


def test_pluie_nationale_recalculee_depuis_la_source(base):
    d = pd.read_csv(RACINE / 'ner-rainfall-subnat-full.csv', parse_dates=['date'])
    d = d[(d['version'] == 'final') & (d['adm_level'] == 2) & d['date'].dt.month.between(6, 9) & (d['date'].dt.year < 2026)]
    # NE006011 couvre deux unités : une seule valeur par date, moyenne pondérée par la surface
    d = d.assign(a=d['rfh'] * d['n_pixels'], b=d['rfh_avg'] * d['n_pixels'])
    g = d.groupby(['PCODE', 'date'])[['a', 'b', 'n_pixels']].sum()
    g = g[['a', 'b']].div(g['n_pixels'], axis=0).reset_index()
    s = g.groupby(g['date'].dt.year)[['a', 'b']].sum()
    recalcul = 100 * s['a'] / s['b']
    publie = pd.read_sql('SELECT * FROM pluies_nationales', base).set_index('year')['pct_normal']
    assert len(publie) == 45
    assert (recalcul - publie).abs().max() < 0.01
    assert publie.idxmax() == 2024


def test_tableau_de_bord_egal_a_la_table(risque, tableau_de_bord):
    page, donnees = tableau_de_bord
    d = pd.DataFrame(donnees['departements']).set_index('pcode')
    r = risque.set_index('pcode').loc[d.index]
    assert len(d) == len(r) == len(risque)
    for colonne in ('sinistres', 'deces', 'maisons', 'niveau_alerte', 'typologie'):
        assert (d[colonne] == r[colonne]).all(), colonne
    assert (d['score_composite'] - r['score_composite']).abs().max() < 0.06


def test_tableau_de_bord_sans_internet(tableau_de_bord):
    page, _ = tableau_de_bord
    assert not re.findall(r'(?:src|href)="(?:https?:)?//', page)
    for fichier in re.findall(r'<script src="([^"]+)"', page):
        assert (RACINE / fichier).is_file(), fichier


def test_les_requetes_sql_repondent(base):
    sql = re.sub(r'--.*', '', (RACINE / '02_requetes_alerte_niger.sql').read_text(encoding='utf-8'))
    requetes = [q for q in sql.split(';') if q.strip()]
    assert len(requetes) == 8
    resultats = [base.execute(q).fetchall() for q in requetes]
    assert all(resultats)
    assert sum(ligne[2] for ligne in resultats[3]) == 473_734      # Q4 : pluie x impact, sans perte
    assert sum(ligne[2] for ligne in resultats[4]) == 473_734      # Q5 : bilan régional


def test_readme_a_jour(risque):
    lisible = (RACINE / 'README.md').read_text(encoding='utf-8').replace('\u00a0', ' ').replace('\u202f', ' ')
    nb = risque['niveau_alerte'].value_counts()
    for attendu in ('473 734 personnes sinistrées', '123 décès', f'{len(risque)} départements',
                    f"{nb['Alerte maximale']} en **Alerte maximale**", f"{nb['Veille']} en **Veille**"):
        assert attendu in lisible, attendu
