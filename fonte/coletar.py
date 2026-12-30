"""Busca no Portal da Transparência (Ágape) os meses que ainda faltam. Só grava um mês depois de conferir:
o mês devolvido é o pedido, todas as linhas foram lidas, não há matrícula repetida e o tamanho é plausível."""
import re, sys, json, urllib.request, urllib.parse, http.cookiejar, datetime
from concurrent.futures import ThreadPoolExecutor
from ler import ler, juntar
from base import FONTE, carregar, gravar, Pessoas, vocabulario
SITE = 'https://agportal.agapesistemas.com.br'
BASES = ['pmcaninde', 'fmscaninde', 'semedcaninde', 'fmascaninde', 'smttcaninde', 'cmcaninde']
class Recusado(Exception): pass

def abrir(alias):
    o = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    o.addheaders = [('User-Agent', 'Mozilla/5.0')]
    s = o.open(f'{SITE}/AgTransparencia/RH.xhtml?alias={alias}', timeout=120).read().decode('latin-1')
    sel = re.search(r'name="j_id16:j_id35".*?</select>', s, re.S)
    if not sel: raise Recusado('a página do portal mudou de formato')
    # antes de 2025 os dados do portal vêm mal formados
    return o, s, [m for m in re.findall(r'value="([^"]*)"', sel.group(0)) if int(m.split('/')[1]) >= 2025]

def baixar(o, s, mes):
    acao = re.search(r'<form id="j_id16"[^>]*action="([^"]+)"', s).group(1)
    campos = {'j_id16': 'j_id16', 'j_id16:j_id26': '', 'j_id16:j_id28': '', 'j_id16:j_id30': '', 'j_id16:j_id32': '', 'j_id16:j_id35': mes,
              'javax.faces.ViewState': re.search(r'ViewState" value="([^"]+)"', s).group(1)}
    enviar = lambda extra: o.open(SITE + acao, urllib.parse.urlencode({**campos, **extra}).encode(), timeout=120).read()
    # o portal só troca de mês depois de "Pesquisar"; sem isso ele exporta sempre o mês mais recente
    enviar({'AJAXREQUEST': '_viewRoot', 'j_id16:j_id37': 'j_id16:j_id37'})
    d = enviar({'j_id16:j_id47': 'Exportar CSV'})
    if b'Total de Registros' not in d: raise OSError('exportação incompleta')
    return d.decode('utf-8', 'replace')

def comp(m): a, b = m.split('/'); return f'{b}-{int(a):02d}'

def uma(alias, tudo, rever):
    """Devolve (meses lidos, falhas passageiras, recusas). Não grava nada."""
    lidos, falhas, recusas = [], [], []
    try: o, s, meses = abrir(alias)
    except Recusado as e: return lidos, falhas, [f'{alias}: {e}']
    except Exception as e: return lidos, [f'{alias}: {e}'], recusas
    recentes = [m for m in meses if not m.startswith('13/')][:2] if rever else []
    for m in meses:
        c = comp(m)
        if (alias, c) in tudo and m not in recentes: continue
        try:
            linhas, ruins, _ = ler(baixar(o, s, m))
            linhas = juntar(linhas, vocabulario(linhas, *(v for (b, _), v in tudo.items() if b == alias)))
            if any(f"{x['ano']}-{x['mes']:02d}" != c for x in linhas): raise Recusado('o portal devolveu outro mês')
            if ruins or not linhas: raise Recusado(f'{len(ruins)} linhas ilegíveis de {len(linhas)}')
            if len({x['mat'] for x in linhas}) != len(linhas): raise Recusado('matrículas repetidas')
            antes = [len(v) for (b, k), v in sorted(tudo.items()) if b == alias and k < c and k.endswith('-13') == c.endswith('-13')]
            if antes and not antes[-1] / 5 <= len(linhas) <= antes[-1] * 5: raise Recusado(f'{len(linhas)} registros, contra {antes[-1]} antes')
            lidos.append((c, linhas))
        except Recusado as e: recusas.append(f'{alias} {m}: {e}')
        except Exception as e: falhas.append(f'{alias} {m}: {e}')
    return lidos, falhas, recusas

def main():
    hoje = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3)))
    tudo = carregar(); pessoas = Pessoas(tudo)
    rever = '--rever' in sys.argv or hoje.weekday() == 6   # aos domingos confere se os 2 últimos meses foram corrigidos
    with ThreadPoolExecutor(len(BASES)) as ex: res = list(ex.map(lambda a: uma(a, tudo, rever), BASES))
    for alias, (lidos, falhas, recusas) in zip(BASES, res):
        for c, linhas in sorted(lidos, key=lambda t: t[0]):
            for x in linhas: x['pessoa'] = pessoas.quem(alias, x['mat'], ' '.join(x['nome'].split()))
            gravar(alias, c, linhas); print(f'{alias} {c}: {len(linhas)} registros')
        for f in falhas: print('não respondeu, tenta de novo na próxima vez:', f)
        for r in recusas: print('RECUSADO:', r)
    tudo_ok = not any(f or r for _, f, r in res)
    if tudo_ok: (FONTE/'verificado.txt').write_text(hoje.strftime('%Y-%m-%d'))
    print('Verificação completa.' if tudo_ok else 'Verificação incompleta.')
    # erro só quando alguém precisa olhar: dado recusado ou portal inteiro fora do ar
    sys.exit(1 if any(r for *_, r in res) or all(f and not l for l, f, _ in res) else 0)

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); main()
