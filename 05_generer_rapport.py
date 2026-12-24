"""Écrit 04_business_report_alerte_niger.pdf à partir de niger_alerte.db.

Tous les chiffres du rapport viennent de la base que produit le notebook :
relancer le notebook puis ce script suffit pour que le rapport suive les données.

    python 05_generer_rapport.py
"""
import io
import sqlite3

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (HRFlowable, Image, KeepTogether, Paragraph,
                                SimpleDocTemplate, Spacer, Table, TableStyle)
from scipy.stats import spearmanr

SORTIE = '04_business_report_alerte_niger.pdf'
BLEU, ROUGE, ACCENT, GRIS = '#1b3a57', '#c0392b', '#2980b9', '#6c757d'
NIVEAUX = {'Alerte maximale': '#c0392b', 'Alerte': '#e67e22', 'Veille': '#27ae60'}
SEUIL = 115

# --------------------------------------------------------------------- données
con = sqlite3.connect('niger_alerte.db')
lire = lambda t: pd.read_sql(f'SELECT * FROM {t}', con)
risque, nat, bilans, suivi, seuils, ocha = map(lire, [
    'risque_2025', 'pluies_nationales', 'bilans_annuels', 'suivi_dekades', 'seuils_r1q', 'inondations_2025'])
con.close()


def n(x, dec=0):
    """1234567.8 -> '1 234 568' (espace insécable, virgule décimale)."""
    return f'{x:,.{dec}f}'.replace(',', '\u00a0').replace('.', ',')


total, deces = risque['sinistres'].sum(), risque['deces'].sum()
regions = risque.groupby('region')['sinistres'].sum().sort_values(ascending=False)
top10 = risque.nlargest(10, 'sinistres')
niveaux = risque['niveau_alerte'].value_counts()
pluie = nat.set_index('year')['pct_normal']
rang = pluie.rank(ascending=False).astype(int)
rho = spearmanr(bilans['pct_normal'], bilans['sinistres'])[0]
fin_aout = suivi.set_index('pluie_connue_au').loc['31 août']
juillet = suivi.set_index('pluie_connue_au').loc['10 juil.']
voisines = risque.loc[risque['pcode'] != risque['pcode_pluie']]
s130, s170 = (seuils.set_index('seuil_r1q').loc[s] for s in (130, 170))
a = risque[risque['typologie'].str.startswith('A')]

# ----------------------------------------------------------------- mise en page
st = {
    'titre': ParagraphStyle('titre', fontName='Helvetica-Bold', fontSize=19, leading=24, alignment=TA_CENTER, textColor=BLEU),
    'sous': ParagraphStyle('sous', fontName='Helvetica', fontSize=10.5, leading=14, alignment=TA_CENTER, textColor=GRIS),
    'mini': ParagraphStyle('mini', fontName='Helvetica', fontSize=7.8, leading=11, alignment=TA_CENTER, textColor=GRIS),
    'h': ParagraphStyle('h', fontName='Helvetica-Bold', fontSize=13, leading=16, spaceBefore=12, spaceAfter=6, textColor=BLEU),
    'p': ParagraphStyle('p', fontName='Helvetica', fontSize=9.2, leading=13.4, spaceAfter=6, alignment=TA_JUSTIFY),
    'kv': ParagraphStyle('kv', fontName='Helvetica-Bold', fontSize=14, leading=18, alignment=TA_CENTER, textColor=ROUGE),
    'kl': ParagraphStyle('kl', fontName='Helvetica', fontSize=6.8, leading=9, alignment=TA_CENTER, textColor=GRIS),
}
LARGEUR = A4[0] - 4 * cm
P = lambda t, s='p': Paragraph(t, st[s])


def image(fig, largeur=LARGEUR):
    tampon = io.BytesIO()
    fig.savefig(tampon, format='png', dpi=200, bbox_inches='tight')
    plt.close(fig)
    l, h = fig.get_size_inches()
    tampon.seek(0)
    im = Image(tampon)
    im.drawWidth, im.drawHeight = largeur, largeur * im.imageHeight / im.imageWidth
    return im


def tableau(lignes, largeurs, centre=()):
    t = Table(lignes, colWidths=largeurs, repeatRows=1)
    t.setStyle(TableStyle([
        ('FONT', (0, 0), (-1, -1), 'Helvetica', 7.8), ('FONT', (0, 0), (-1, 0), 'Helvetica-Bold', 7.8),
        ('BACKGROUND', (0, 0), (-1, 0), BLEU), ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, '#f4f6f8']),
        ('GRID', (0, 0), (-1, -1), 0.4, '#d5dbe1'), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 4), ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        *[('ALIGN', (c, 0), (c, -1), 'CENTER') for c in centre]]))
    return t


plt.rcParams.update({'font.size': 8.5, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.grid': True, 'grid.color': '#eeeeee', 'axes.axisbelow': True,
                     'axes.edgecolor': '#adb5bd', 'font.family': 'DejaVu Sans'})

# --------------------------------------------------------------------- figures
fig, ax = plt.subplots(figsize=(8, 2.5))
ax.bar(nat['year'], nat['pct_normal'], color=[ROUGE if y in (2024, 2025) else ACCENT if p >= SEUIL else '#b8c2cc'
                                               for y, p in zip(nat['year'], nat['pct_normal'])], width=.75)
ax.axhline(SEUIL, color=ROUGE, ls='--', lw=.9)
ax.axhline(100, color='#495057', lw=.8)
ax.set_ylim(40, 158); ax.set_ylabel('% de la normale'); ax.grid(axis='x', visible=False)
ax.set_xlim(1979.8, 2028.5)
for y, dx, ha in ((2020, 0, 'center'), (2024, 0, 'center'), (2025, .6, 'left')):
    ax.annotate(f'{n(pluie[y])} %', (y + dx, pluie[y]), ha=ha, va='bottom', fontsize=7.5)
f_nat = image(fig)

fig, (ax, bx) = plt.subplots(1, 2, figsize=(8, 2.55))
ax.scatter(bilans['pct_normal'], bilans['sinistres'], s=34, color=ROUGE, zorder=3)
DECALAGE = {2023: (6, -9), 2019: (6, -2), 2021: (6, 3)}
for _, b in bilans.iterrows():
    ax.annotate(str(int(b['annee'])), (b['pct_normal'], b['sinistres']), fontsize=7.5,
                textcoords='offset points', xytext=DECALAGE.get(int(b['annee']), (6, -3)))
ax.set_yscale('log'); ax.set_xlim(85, 160); ax.set_ylim(1.2e5, 2.2e6)
ax.set_yticks([2e5, 5e5, 1e6, 2e6], ['200 000', '500 000', '1 million', '2 millions']); ax.minorticks_off()
ax.set_xlabel('Pluie nationale (% de la normale)'); ax.set_title('Personnes sinistrées par saison', fontsize=9)
bx.plot(suivi['pluie_connue_au'], suivi['correlation_avec_saison'], color=ACCENT, lw=2, marker='o', ms=4)
bx.set_ylim(0, 1.05); bx.tick_params(axis='x', rotation=45); bx.set_xlabel("Pluie connue jusqu'au")
bx.set_title('Ressemblance avec la saison entière (1 = identique)', fontsize=9)
fig.tight_layout()
f_signal = image(fig)

fig, ax = plt.subplots(figsize=(8, 2.35))
ax.barh(top10['departement'] + ' (' + top10['region'] + ')', top10['sinistres'], color=ROUGE, height=.7)
for i, v in enumerate(top10['sinistres']):
    ax.text(v + 700, i, n(v), va='center', fontsize=7.5)
ax.invert_yaxis(); ax.grid(axis='y', visible=False); ax.set_xlabel('Personnes sinistrées')
ax.xaxis.set_major_formatter(lambda v, _: n(v))
f_top = image(fig)

fig, (ax, bx) = plt.subplots(1, 2, figsize=(8, 2.55))
for niv, c in NIVEAUX.items():
    r = risque[risque['niveau_alerte'] == niv]
    ax.scatter(r['r1q_max'], r['sinistres'] + 1, s=18, color=c, label=niv)
ax.set_yscale('log'); ax.set_xlabel('Pic de pluie sur 1 mois (% de la normale)')
ax.set_title('Personnes sinistrées par département', fontsize=9); ax.legend(fontsize=7, frameon=False)
bx.plot(seuils['seuil_r1q'], 100 * seuils['sensibilité'], color=ROUGE, marker='o', ms=4, label='crises détectées')
bx.plot(seuils['seuil_r1q'], 100 * seuils['spécificité'], color=ACCENT, marker='o', ms=4, label='fausses alertes évitées')
bx.set_xlabel("Seuil d'alerte (% de la normale)"); bx.set_title('Part en %, selon le seuil choisi', fontsize=9)
bx.legend(fontsize=7, frameon=False, loc='center left')
fig.tight_layout()
f_ou = image(fig)

# ----------------------------------------------------------------------- texte
kpi = [(n(total), 'PERSONNES SINISTRÉES<br/>(29/09/2025)'), (n(deces), 'DÉCÈS'),
       (n(ocha['Aires de cultures inondées  /ha'].sum()) + ' ha', 'CULTURES INONDÉES'),
       (n(pluie[2024]) + ' %', 'PLUIES 2024<br/>RECORD SUR 45 SAISONS'),
       (n(niveaux['Alerte maximale']), 'DÉPARTEMENTS EN<br/>ALERTE MAXIMALE')]
bandeau = Table([[P(v, 'kv') for v, _ in kpi], [P(l, 'kl') for _, l in kpi]], colWidths=[LARGEUR / 5] * 5)
bandeau.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), '#f8f9fa'), ('BOX', (0, 0), (-1, -1), .5, '#ced4da'),
                             ('LINEAFTER', (0, 0), (-2, -1), .5, '#ced4da'), ('VALIGN', (0, 0), (-1, -1), 'TOP')]))

corps = [
    P("Système d'alerte précoce inondations au Niger", 'titre'),
    P('Analyse de la saison 2025 et de ce que la pluie permet, ou non, d’anticiper', 'sous'),
    P('Rapport de synthèse · Version corrigée, décembre 2026 · Sources : WFP (CHIRPS, MODIS), OCHA Niger', 'mini'),
    Spacer(1, 6), HRFlowable(width='100%', color=BLEU, thickness=1), Spacer(1, 6), bandeau,

    P('Résumé exécutif', 'h'),
    P(f'<b>1. La pluie nationale suit la gravité des années.</b> Sur les neuf saisons dont un bilan national est publié '
      f'(2017 à 2025), plus la saison est pluvieuse, plus il y a de sinistrés (corrélation de rang : {n(rho, 2)}). '
      f'Les deux saisons les plus pluvieuses, 2024 et 2020, ont aussi les deux bilans les plus lourds.'),
    P(f'<b>2. Mais le signal arrive tard.</b> Il ne devient fiable que vers la fin août, quand '
      f'{n(fin_aout["part_pluie_normale"])} % de la pluie normale est déjà tombée. Il confirme une saison grave ; '
      f'il ne la prévoit pas avant les pluies.'),
    P('<b>3. La pluie ne dit pas où tombent les dégâts.</b> En 2025, les départements où la pluie a été la plus anormale '
      'ne sont pas ceux qui comptent le plus de sinistrés. Une alerte fondée sur la seule pluie préviendrait presque '
      'tout le pays, ou manquerait la plupart des crises.'),
    P(f'<b>Recommandation.</b> Utiliser la pluie nationale comme signal de renforcement en cours de saison, et préparer les '
      f'plans de contingence à partir des bilans passés : {n(top10["sinistres"].sum() / total * 100)} % des sinistrés de '
      f'2025 vivent dans dix départements, et {n(top10["sinistres"].iloc[0] / total * 100)} % dans le seul département de '
      f'{top10["departement"].iloc[0]}.'),
    P(f'<b>Ce qui change par rapport à la version de juillet 2026.</b> Trois zones écartées de l’analyse y sont '
      f'réintégrées, dont la ville de Zinder ({n(voisines["sinistres"].max())} sinistrés, deuxième zone la plus touchée du '
      f'pays). Cinq départements présents sur deux lignes dans le fichier OCHA sont additionnés. Le signal de pluie est '
      f'testé sur neuf saisons au lieu de deux.'),

    P('1. Données', 'h'),
    tableau([['Jeu de données', 'Source', 'Couverture', 'Rôle dans l’analyse'],
             ['Pluies par dix jours', 'WFP / CHIRPS', '1981–2026, 63 départements', 'Signal de pluie'],
             ['Situation des inondations', 'OCHA Niger', f'{len(risque)} départements, 29/09/2025', 'Dégâts constatés'],
             ['Bilans nationaux', 'OCHA, UNICEF, gouvernement, presse', '2017–2025, 9 saisons', 'Test du signal national'],
             ['Électeurs inscrits', 'CENI', '2020, 67 départements', 'Population approchée'],
             ['Végétation (NDVI)', 'WFP / MODIS', '2002–2026', 'Lecture complémentaire']],
            [3.6 * cm, 5.4 * cm, 4.4 * cm, 3.6 * cm]),

    P('2. Le signal national : 45 ans de pluies', 'h'), f_nat,
    P(f'Fig. 1 — Pluies nationales de juin à septembre, en % de la normale. Pointillé : seuil de {SEUIL} %.', 'mini'), Spacer(1, 5),
    P(f'{n((nat["pct_normal"] >= SEUIL).sum())} saisons sur {len(nat)} atteignent {SEUIL} % de la normale. 2024 est la plus '
      f'pluvieuse ({n(pluie[2024])} %) ; 2025 arrive au {rang[2025]}e rang ({n(pluie[2025], 1)} %) et a pourtant sinistré près d’un '
      f'demi-million de personnes.'),
    f_signal,
    P('Fig. 2 (gauche) — Chaque point est une saison. Fig. 3 (droite) — À partir de quand le cumul de pluie renseigne sur la saison.', 'mini'),
    Spacer(1, 5),
    P(f'<b>Un lien net, avec deux réserves.</b> Il y a des sinistrés chaque année : 2017 en compte plus de 200 000 avec une '
      f'pluie inférieure à la normale ({n(pluie[2017])} %). Et neuf saisons, c’est peu ; les bilans n’ont ni la même date '
      f'd’arrêté ni toujours la même méthode. Le lien avec le nombre de décès, lui, n’est pas établi.'),
    P(f'<b>Un signal de cours de saison.</b> Au 10 juillet, le cumul de pluie ne renseigne presque pas sur la saison entière '
      f'(corrélation de {n(juillet["correlation_avec_saison"], 2)}). Au 31 août, les {int(fin_aout["alertes"])} alertes au seuil de '
      f'{SEUIL} % sont toutes justes, mais {int(fin_aout["saisons_humides"] - fin_aout["alertes_justes"])} saisons humides sur '
      f'{int(fin_aout["saisons_humides"])} ne sont pas encore signalées.'),

    KeepTogether([P('3. Bilan humain 2025', 'h'), f_top,
                  P(f'Fig. 4 — Les dix départements les plus touchés réunissent {n(top10["sinistres"].sum())} des '
                    f'{n(total)} personnes sinistrées.', 'mini'), Spacer(1, 5),
                  P(f'{regions.index[0]} ({n(regions.iloc[0])}), {regions.index[1]} ({n(regions.iloc[1])}) et '
                    f'{regions.index[2]} ({n(regions.iloc[2])}) concentrent {n(regions.iloc[:3].sum() / total * 100)} % des '
                    f'sinistrés.')]),

    KeepTogether([P('4. La pluie ne dit pas où tombent les dégâts', 'h'), f_ou,
                  P('Fig. 5 (gauche) — Un point par département, 2025. Fig. 6 (droite) — Effet du seuil d’alerte ; une crise = au moins 5 000 sinistrés.', 'mini')]),
    Spacer(1, 5),
    P(f'À 130 %, une alerte détecterait {n(100 * s130["sensibilité"])} % des crises, mais elle concernerait '
                    f'{int(s130["départements_en_alerte"])} départements sur {len(risque)}. À 170 %, elle en manquerait '
                    f'{n(100 - 100 * s170["sensibilité"])} %. On attribue souvent la différence à l’exposition : population, '
                    f'maisons en banco, zones inondables. C’est plausible, mais ces données ne le démontrent pas : le nombre '
                    f'd’électeurs inscrits n’explique guère mieux la répartition des dégâts.'),

    KeepTogether([P('5. Classement des départements', 'h'),
                  P(f'Le score combine la pluie de 2025, comparée à l’historique du département, et le nombre de sinistrés. '
                    f'Il ordonne la réponse après coup : il contient déjà les sinistrés, il ne peut donc pas servir de prévision. '
                    f'Résultat : <b>{niveaux["Alerte maximale"]} départements en Alerte maximale, {niveaux["Alerte"]} en Alerte, '
                    f'{niveaux["Veille"]} en Veille</b>. Le groupe « A – Prioritaire » du regroupement automatique réunit '
                    f'{len(a)} départements et {n(a["sinistres"].sum())} sinistrés.'),
                  tableau([['Département', 'Région', 'Score', 'Niveau', 'Sinistrés', 'Pluie (% norm.)']] + [
                      [r.departement, r.region, n(r.score_composite, 1), r.niveau_alerte, n(r.sinistres), n(r.pluie_pct_normale)]
                      for r in risque.nlargest(10, 'score_composite').itertuples()],
                      [4 * cm, 3 * cm, 2 * cm, 3.2 * cm, 2.4 * cm, 2.4 * cm], centre=(2, 3, 4, 5)),
                  Spacer(1, 3), P('Tab. 1 — Les dix premiers départements par score, saison 2025.', 'mini')]),

    P('6. Limites', 'h'),
    P(f'<b>Le score n’est pas une prévision</b> : il utilise les sinistrés de 2025. <b>Une seule saison par département</b> : les '
      f'dégâts ne sont détaillés que pour 2025, ce qui ne permet pas de tester un modèle spatial. <b>Pluie voisine</b> : '
      f'{", ".join(voisines["departement"])} n’existent pas dans la nomenclature du WFP et reçoivent la pluie du département '
      f'voisin. <b>Bilans nationaux</b> : ils viennent de sources différentes et sont à recouper avant toute citation.'),

    P('7. Recommandations', 'h'),
    P('<b>Tout de suite</b> — suivre le cumul national tous les dix jours et renforcer les moyens dès qu’il dépasse le seuil en '
      'août ; à défaut d’autres bilans par département, prépositionner les stocks à partir des zones les plus touchées en 2025. <b>Ensuite</b> — remplacer les sinistrés par '
      'une mesure d’exposition indépendante (population WorldPop, bâti en zone inondable) et réunir les bilans par département '
      'de plusieurs années. <b>Pour gagner du temps</b> — tester les prévisions de pluie à dix jours et les images satellite '
      'FloodScan, qui pourraient avancer l’alerte.'),
    Spacer(1, 6), HRFlowable(width='100%', color='#ced4da', thickness=.5), Spacer(1, 4),
    P('Fichiers associés : 01_eda_alerte_precoce_niger.ipynb · 02_requetes_alerte_niger.sql · 03_dashboard_alerte_niger.html · '
      'risque_departements_2025.csv. Projet de démonstration : il ne remplace pas les dispositifs officiels d’alerte.', 'mini'),
]


def pied(canvas, doc):
    canvas.setFont('Helvetica', 7.5)
    canvas.setFillColor(GRIS)
    canvas.drawCentredString(A4[0] / 2, 1.1 * cm, f'Page {doc.page}')


SimpleDocTemplate(SORTIE, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.7 * cm, bottomMargin=1.8 * cm,
                  title="Système d'alerte précoce inondations — Niger", invariant=1).build(corps, onFirstPage=pied, onLaterPages=pied)
print('Écrit :', SORTIE)
