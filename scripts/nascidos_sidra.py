"""Nascidos vivos por município (IBGE, Estatísticas do Registro Civil, tabela 2609 do SIDRA).

Uso:  python3 scripts/nascidos_sidra.py AM CE PA PB RJ SP     (sem argumento: todos os estados em uf/)
Grava dados/nascidos_vivos.csv (mun,ano,n): nascidos vivos registrados no ano, pelo município de residência da mãe.
Rodar de novo substitui os estados pedidos.
Obs.: é o registro em cartório. No Norte há algum sub-registro (nascimentos registrados com atraso ou não registrados),
então o número absoluto pode ficar um pouco abaixo do SINASC; a tendência ao longo dos anos é o que usamos.
"""
import sys, os, json, time, urllib.request, pandas as pd

COD = {'RO':11,'AC':12,'AM':13,'RR':14,'PA':15,'AP':16,'TO':17,'MA':21,'PI':22,'CE':23,'RN':24,'PB':25,'PE':26,'AL':27,'SE':28,'BA':29,
       'MG':31,'ES':32,'RJ':33,'SP':35,'PR':41,'SC':42,'RS':43,'MS':50,'MT':51,'GO':52,'DF':53}
OUT = 'dados/nascidos_vivos.csv'
ufs = sys.argv[1:] or sorted(os.listdir('uf'))
rows = []
for uf in ufs:
    url = f'https://apisidra.ibge.gov.br/values/t/2609/n6/in%20n3%20{COD[uf]}/v/all/p/all/c232/0/c240/0/c2/0'
    for t in range(4):
        try:
            with urllib.request.urlopen(url, timeout=180) as r: d = json.load(r); break
        except Exception as e:
            print(uf, 'tentativa', t + 1, e); time.sleep(10)
    n0 = len(rows)
    for r in d[1:]:
        if r['D2N'] == 'Nascidos vivos registrados no ano' and r['V'] not in ('-', '...', 'X', ''):
            rows.append((int(r['D1C']), int(r['D3C']), int(r['V'])))
    print(uf, 'linhas:', len(rows) - n0)
novo = pd.DataFrame(rows, columns=['mun', 'ano', 'n'])
if os.path.exists(OUT):
    v = pd.read_csv(OUT); novo = pd.concat([v[~(v.mun // 100000).isin([COD[u] for u in ufs])], novo])
novo.sort_values(['mun', 'ano']).to_csv(OUT, index=False)
print('gravado', OUT, len(novo))
