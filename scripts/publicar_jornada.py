"""Gera a cópia do Raio-X que roda dentro do Reezu Jornada, a partir de plataforma/ (rode antes o make_platform.py).

Uso:  python3 scripts/publicar_jornada.py <pasta do repositório reezu-jornada>

O que muda em relação a plataforma/:
- Página: app/Paginas/raiox.html, com os marcadores que o Jornada preenche por escola
  (__RX_STATES__: só os estados que o usuário pode ver; __RX_BASE__: endereço dos dados; __RX_INEP__: abre direto na escola)
  e o aviso de altura para o quadro (iframe) do ambiente Mercado.
- Dados: dados/raiox/data/*.json.gz (compactados; o Jornada entrega como estão) e dados/raiox/estados.json.
  Estados sem quadrados na plataforma (mapa pequeno) são divididos em quadrados de 0,1 grau, para carregar rápido.
A pasta dados/raiox/data é refeita do zero a cada execução.
"""
import sys, os, re, json, gzip, glob, math, shutil, collections

J = sys.argv[1]
P = 'plataforma'
assert os.path.isdir(J + '/app/Paginas'), 'não parece o repositório reezu-jornada: ' + J

# ---------- página ----------
h = open(P + '/index.html', encoding='utf-8').read()
def troca(a, b, n=1):
    global h
    assert h.count(a) == n, f'trecho esperado {n}x no index.html, achado {h.count(a)}x: {a[:70]}'
    h = h.replace(a, b)
h = re.sub(r'<script>window\.STATES=.*?;</script>', '<script>window.STATES=__RX_STATES__;window.RX_BASE=__RX_BASE__;window.RX_INEP=__RX_INEP__;</script>', h, count=1, flags=re.S)
assert '__RX_STATES__' in h
troca("getJ('data/'+uf+'_setores.json')", "getJ(RX_BASE+uf+'_setores.json')")
troca("getJ('data/'+uf+'_s/'+", "getJ(RX_BASE+uf+'_s/'+")
troca("fetch('data/'+s.uf+'_esc.json')", "fetch(RX_BASE+s.uf+'_esc.json')")
troca("const h=(location.hash||'').replace('#','');", "const h=(location.hash||'').replace('#','')||(window.RX_INEP?'e'+window.RX_INEP:'');")
troca("  else st.center={lat:-3.8163473,lon:-38.5389519,name:'Ponto de exemplo em Fortaleza',school:null,uf:'CE'};",
      "  else if(STATES.some(x=>x.uf==='CE'))st.center={lat:-3.8163473,lon:-38.5389519,name:'Ponto de exemplo em Fortaleza',school:null,uf:'CE'};\n"
      "  else{const b=STATES[0].bbox;st.center={lat:(b[2]+b[3])/2,lon:(b[0]+b[1])/2,name:'Centro de '+STATES[0].nome,school:null,uf:STATES[0].uf}}")
troca('</body>', '<script>(function(){function h(){try{parent.postMessage({rxAltura:document.documentElement.scrollHeight},location.origin)}catch(e){}}new ResizeObserver(h).observe(document.body);window.addEventListener("load",h);setInterval(h,1500)})();</script>\n</body>')
assert "'data/'" not in h, 'ficou algum endereço data/ sem trocar'
open(J + '/app/Paginas/raiox.html', 'w', encoding='utf-8').write(h)

# ---------- dados ----------
OUT = J + '/dados/raiox/data'
if os.path.exists(OUT): shutil.rmtree(OUT)
os.makedirs(OUT)
def gz(obj_or_path, dest):
    raw = open(obj_or_path, 'rb').read() if isinstance(obj_or_path, str) else json.dumps(obj_or_path, separators=(',', ':'), ensure_ascii=False).encode()
    with open(dest, 'wb') as f: f.write(gzip.compress(raw, compresslevel=9, mtime=0))  # mtime fixo: arquivo igual não aparece como alterado no Git

T = 0.1
estados = []
for st in json.load(open(P + '/states.json', encoding='utf-8')):
    uf = st['uf']; e = {k: st[k] for k in ('uf', 'nome', 'bbox', 'n')}
    gz(f'{P}/data/{uf}_esc.json', f'{OUT}/{uf}_esc.json.gz')
    os.makedirs(f'{OUT}/{uf}_s')
    if st.get('tiles'):
        for f in glob.glob(f'{P}/data/{uf}_s/*.json'):
            gz(f, f'{OUT}/{uf}_s/{os.path.basename(f)}.gz')
        e.update(tile=st['tile'], sub=st['sub'], tiles=st['tiles'])
    else:
        grp = collections.defaultdict(list)
        for r in json.load(open(f'{P}/data/{uf}_setores.json', encoding='utf-8'))['s']:
            grp[f'b_{math.floor(r[10] / T)}_{math.floor(r[11] / T)}'].append(r)
        for k, rs in grp.items(): gz({'s': rs}, f'{OUT}/{uf}_s/{k}.json.gz')
        e.update(tile=T, sub=T, tiles=sorted(grp))
    estados.append(e)
    print(uf, 'quadrados:', len(e['tiles']))
json.dump(estados, open(J + '/dados/raiox/estados.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
n = sum(len(fs) for _, _, fs in os.walk(OUT)); mb = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(OUT) for f in fs) / 1e6
print(f'Jornada: {len(estados)} estados, {n} arquivos, {mb:.1f} MB em {OUT}')
