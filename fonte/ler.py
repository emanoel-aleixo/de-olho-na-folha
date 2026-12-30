"""Lê um CSV exportado do portal da transparência.
- As colunas mudam de posição de uma página para outra: cada linha é lida pelo conteúdo, não pela posição.
- Um registro cortado pela quebra de página sai em duas linhas, com os valores repetidos: aqui ele volta a ser um só."""
import csv, io, re
DATA = re.compile(r'^\d\d/\d\d/\d{4}$')
CHAVE = ('cpf', 'mat', 'base', 'bruto', 'desc', 'liq', 'mes', 'ano')

def ler(texto):
    """Devolve (linhas, linhas ilegíveis, total informado pelo portal)."""
    linhas, ruins, total = [], [], None
    for r in csv.reader(io.StringIO(texto)):
        c = [x.strip() for x in r if x.strip()]
        if not c: continue
        if c[0].startswith('Total de Registros'): total = int(c[-1]); continue
        if not re.match(r'^[\d*]{3}\.[\d*]{3}\.', c[0]): continue
        try:
            # a SMTT publica nome e cargo, mas deixa os valores em branco: a linha termina no ano
            if re.match(r'^20\d\d$', c[-1]) and '.' not in c[-1]: c += [None] * 4
            liq, desc, bruto, base = (None if x is None else float(x) for x in c[-1:-5:-1])
            ano, mes, horas, meio = int(c[-5]), int(c[-6]), c[-7], c[1:-7]
            i = next(k for k, x in enumerate(meio) if DATA.match(x))
            linhas.append(dict(cpf=c[0], mat=meio[0], nome=' '.join(meio[1:i]), adm=meio[i], vinc=meio[i+1], lot=meio[i+2],
                               cargo=meio[i+3] if len(meio) > i+3 else '(não informado)', horas=horas,
                               mes=mes, ano=ano, base=base, bruto=bruto, desc=desc, liq=liq))
        except Exception as e: ruins.append((repr(e), c))
    return linhas, ruins, total

def juntar(linhas, conhecidos):
    """Une os registros partidos. `conhecidos[campo]` traz os textos vistos inteiros, para saber se a emenda leva espaço."""
    out = []
    for x in linhas:
        a = out[-1] if out else None
        if a and all(a[k] == x[k] for k in CHAVE):
            for k in ('nome', 'lot', 'cargo', 'vinc'):
                if a[k] != x[k]:
                    colado, espaco = a[k] + x[k], a[k] + ' ' + x[k]
                    a[k] = colado if conhecidos[k].get(colado, 0) > conhecidos[k].get(espaco, 0) else espaco
        else: out.append(dict(x))
    return out
