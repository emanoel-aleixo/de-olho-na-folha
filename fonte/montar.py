"""Gera o site a partir dos dados conferidos em dados/. Com --local, gera também o arquivo avulso."""
import base64, hashlib, json, re, sys
from collections import defaultdict
from base import FONTE, carregar
FIXAS = {'fmscaninde': 'Saúde', 'semedcaninde': 'Educação', 'fmascaninde': 'Assistência Social',
         'smttcaninde': 'SMTT (Trânsito e Transporte)', 'cmcaninde': 'Câmara Municipal'}
BASES = {'pmcaninde': 'Prefeitura', **FIXAS}
REGRAS = [(r'EDUCA', 'Educação'), (r'SA[UÚ]DE', 'Saúde'), (r'SMTT', 'SMTT (Trânsito e Transporte)'), (r'LICITA', 'Licitação e Contratos'), (r'ADMINISTRA', 'Administração'), (r'AGRIC', 'Agricultura, Água e Meio Ambiente'), (r'MEIO AMBIENTE', 'Meio Ambiente'),
  (r'GUARDA', 'Guarda Municipal'), (r'SSP|SEGURAN', 'Segurança Pública'), (r'MULHER', 'Políticas para a Mulher'),
  (r'JUVENTUDE|DESENVOLVIMENTO, ', 'Desenvolvimento, Juventude, Tecnologia e Eventos'), (r'TURISMO', 'Turismo'),
  (r'TRANSPORTE', 'Transporte'), (r'OBRAS', 'Obras e Serviços Públicos'), (r'GABINETE|PREFEITO', 'Gabinete do Prefeito'),
  (r'ESPORTE', 'Esportes'), (r'FINAN', 'Finanças'), (r'CULTURA', 'Cultura'), (r'PROCURADORIA', 'Procuradoria Geral'),
  (r'CONTROL', 'Controladoria Geral'), (r'OUVIDORIA', 'Ouvidoria'), (r'GOVERNO', 'Governo'), (r'PLANEJAMENTO', 'Planejamento')]

CABECA = """<link rel="manifest" href="manifest.webmanifest"><link rel="icon" href="icone-192.png"><link rel="apple-touch-icon" href="apple-touch-icon.png">
<meta property="og:title" content="De Olho na Folha"><meta property="og:description" content="A folha de pagamento de Canindé de São Francisco por secretaria, cargo e mês. Uma iniciativa do Sindiserve-Canindé."><meta property="og:type" content="website"><meta property="og:url" content="https://emanoel-aleixo.github.io/de-olho-na-folha/"><meta property="og:image" content="https://emanoel-aleixo.github.io/de-olho-na-folha/compartilhar.png">"""
MANIFESTO = dict(name='De Olho na Folha', short_name='Olho na Folha', lang='pt-BR', start_url='./', scope='./', display='standalone',
    background_color='#ffffff', theme_color='#373536', icons=[dict(src='icone-192.png', sizes='192x192', type='image/png'),
    dict(src='icone-512.png', sizes='512x512', type='image/png'), dict(src='icone-mascara.png', sizes='512x512', type='image/png', purpose='maskable')])
# com internet, busca a versão mais nova; sem internet (ou se demorar), usa a cópia guardada no aparelho
SW = """const C='folha-VERSAO',A=['./','manifest.webmanifest','icone-192.png'];
self.addEventListener('install',e=>{self.skipWaiting();e.waitUntil(caches.open(C).then(c=>c.addAll(A)))});
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x.startsWith('folha-')&&x!==C).map(x=>caches.delete(x)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{if(e.request.method!=='GET'||new URL(e.request.url).origin!==location.origin||e.request.url.includes('verificado.json'))return;
 const chave=e.request.mode==='navigate'?'./':e.request;
 const rede=fetch(e.request).then(r=>{if(r.ok){const k=r.clone();e.waitUntil(caches.open(C).then(c=>c.put(chave,k)))}return r});
 const guardada=()=>caches.match(chave,{ignoreSearch:true});
 e.respondWith(Promise.race([rede,new Promise(ok=>setTimeout(ok,6000))]).then(async r=>r||await guardada()||rede).catch(async()=>await guardada()||Response.error()))});
"""

def secretaria(base, lot):
    if base in FIXAS: return FIXAS[base]
    for r, n in REGRAS:
        if re.search(r, lot.upper()): return n
    return 'Outros: ' + re.sub(r'^\d+ *- *', '', lot)

def main():
    ids = {k: {} for k in ('pessoa', 'sec', 'cargo', 'vinc')}
    def i(k, v): return ids[k].setdefault(v, len(ids[k]))
    meses, bases = defaultdict(list), defaultdict(list)
    for (base, comp), linhas in carregar().items():
        bases[comp].append(base)
        for x in linhas:
            s = secretaria(base, x['lot'])
            if s.startswith('Outros'): print('sem secretaria definida:', s)
            cargo = re.sub(r'\s*\|\s*[\d.,]+$', '', re.sub(r'\s+', ' ', x['cargo'])).upper()
            meses[comp].append([i('pessoa', x['pessoa']), i('sec', s), i('cargo', cargo), i('vinc', x['vinc']), 0, x['base'], x['bruto'], x['desc'], x['liq']])
    d = dict(meses=dict(sorted(meses.items())), bases=bases, nomesBases=BASES, pessoas=[k.split('#')[0] for k in ids['pessoa']],
             **{k: list(ids[k]) for k in ('sec', 'cargo', 'vinc')})
    img = lambda n: 'data:image/webp;base64,' + base64.b64encode((FONTE/n).read_bytes()).decode()
    modelo = (FONTE/'modelo.html').read_text(encoding='utf-8').replace('/*LOGO*/', img('logo.webp')).replace('/*OLHO*/', img('logo-olho.webp'))
    js = lambda: json.dumps(d, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    versao = hashlib.sha1((modelo + js() + CABECA + SW).encode()).hexdigest()[:10]
    site = FONTE.parent; estado = site/'verificado.json'
    antigo = json.loads(estado.read_text()) if estado.exists() else {}
    verificado = (FONTE/'verificado.txt').read_text().strip()
    if antigo.get('versao') != versao or not (site/'index.html').exists():
        d.update(gerado='/'.join(reversed(verificado.split('-'))), versao=versao, verificado=verificado)
        pagina = modelo.replace('/*DADOS*/null', js())
        pagina = pagina.replace('<!--SITE-->', CABECA).replace('/*OFFLINE*/', "if('serviceWorker'in navigator)navigator.serviceWorker.register('sw.js');")
        (site/'index.html').write_text(pagina, encoding='utf-8', newline='\n')
        (site/'manifest.webmanifest').write_text(json.dumps(MANIFESTO, ensure_ascii=False), encoding='utf-8', newline='\n')
        (site/'sw.js').write_text(SW.replace('VERSAO', versao), encoding='utf-8', newline='\n')
        print('nova versão', versao)
    else: print('nada mudou')
    if '--local' in sys.argv:
        d.update(gerado='/'.join(reversed(verificado.split('-'))), versao=versao, verificado=verificado)
        (site.parent/'De Olho na Folha.html').write_text(modelo.replace('/*DADOS*/null', js()), encoding='utf-8', newline='\n')
    estado.write_text(json.dumps(dict(versao=versao, verificado=verificado)), newline='\n')
    print(f'{len(meses)} competências, {sum(map(len, meses.values()))} registros')
if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); main()
