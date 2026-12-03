"""Matrículas por série das escolas privadas, a partir dos microdados do Censo Escolar (INEP).

Uso:  python3 scripts/series_inep.py microdados_censo_escolar_2023.zip microdados_censo_escolar_2024.zip ...
      (baixe os .zip em https://download.inep.gov.br/dados_abertos/microdados_censo_escolar_{ANO}.zip)
Grava dados/series_privadas_BR.parquet com uma linha por escola privada e ano:
  CO_ENTIDADE, ANO, CRE, PRE, F1..F9, M1, M2, M3  (Ensino Médio = propedêutico + técnico integrado + normal; o 4º ano entra no M3)
Rodar de novo com outros anos acrescenta ou substitui esses anos.
"""
import sys, os, re, zipfile, pandas as pd

OUT = 'dados/series_privadas_BR.parquet'
F = {'CRE': ['QT_MAT_INF_CRE'], 'PRE': ['QT_MAT_INF_PRE'],
     **{f'F{i}': [f'QT_MAT_FUND_AI_{i}'] for i in range(1, 6)},
     **{f'F{i}': [f'QT_MAT_FUND_AF_{i}'] for i in range(6, 10)},
     **{f'M{i}': [f'QT_MAT_MED_{t}_{i}' for t in ('PROP', 'CT', 'NM')] for i in (1, 2)},
     'M3': [f'QT_MAT_MED_{t}_{i}' for t in ('PROP', 'CT', 'NM') for i in (3, 4)]}
cols = ['CO_ENTIDADE', 'TP_DEPENDENCIA'] + sorted({c for v in F.values() for c in v})

partes = []
for z in sys.argv[1:]:
    with zipfile.ZipFile(z) as zf:
        nome = [n for n in zf.namelist() if re.search(r'microdados_ed_basica_\d{4}\.csv$', n)][0]
        ano = int(re.search(r'(\d{4})\.csv$', nome).group(1))
        d = pd.read_csv(zf.open(nome), sep=';', encoding='latin-1', usecols=lambda c: c in cols, dtype={'CO_ENTIDADE': str})
    d = d[d.TP_DEPENDENCIA == 4]
    o = pd.DataFrame({'CO_ENTIDADE': d.CO_ENTIDADE, 'ANO': ano})
    for k, v in F.items(): o[k] = d[[c for c in v if c in d]].fillna(0).sum(axis=1).astype('int32')
    print(ano, 'escolas privadas:', len(o), '| alunos:', int(o.drop(columns=['CO_ENTIDADE', 'ANO']).sum().sum()))
    partes.append(o)

novo = pd.concat(partes)
if os.path.exists(OUT):
    velho = pd.read_parquet(OUT); novo = pd.concat([velho[~velho.ANO.isin(novo.ANO.unique())], novo])
novo.sort_values(['ANO', 'CO_ENTIDADE']).to_parquet(OUT, index=False)
print('gravado', OUT, novo.groupby('ANO').size().to_dict())
