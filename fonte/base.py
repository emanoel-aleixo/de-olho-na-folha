"""Guarda a folha já conferida, um CSV por base e mês, sem CPF. A pessoa é reconhecida pela matrícula; homônimos ganham '#2', '#3'..."""
import csv, pathlib
from collections import Counter, defaultdict
FONTE = pathlib.Path(__file__).parent; DADOS = FONTE/'dados'
CAMPOS = ['pessoa', 'mat', 'vinc', 'lot', 'cargo', 'base', 'bruto', 'desc', 'liq']

def carregar():
    tudo = {}
    for f in sorted(DADOS.glob('*.csv')):
        with f.open(encoding='utf-8', newline='') as h: ls = list(csv.DictReader(h))
        for x in ls:
            for k in CAMPOS[5:]: x[k] = float(x[k]) if x[k] else None
        tudo[tuple(f.stem.split('_'))] = ls
    return tudo

def gravar(base, comp, linhas):
    DADOS.mkdir(exist_ok=True)
    with (DADOS/f'{base}_{comp}.csv').open('w', encoding='utf-8', newline='') as h:
        w = csv.DictWriter(h, CAMPOS, extrasaction='ignore', lineterminator='\n'); w.writeheader(); w.writerows(linhas)

class Pessoas:
    def __init__(s, tudo):
        s.mat, s.nomes = {}, defaultdict(set)
        for (b, _), ls in tudo.items():
            for x in ls: s.mat[b, x['mat']] = x['pessoa']; s.nomes[x['pessoa'].split('#')[0]].add(x['pessoa'])
    def quem(s, base, mat, nome):
        if (base, mat) not in s.mat:
            ja = s.nomes[nome]
            # nome novo ou único: é a mesma pessoa; se já há homônimos, não dá para saber qual, então abre outro registro
            p = nome if not ja else next(iter(ja)) if len(ja) == 1 else f'{nome}#{len(ja)+1}'
            s.mat[base, mat] = p; ja.add(p)
        return s.mat[base, mat]

def vocabulario(*listas):
    v = {k: Counter() for k in ('nome', 'lot', 'cargo', 'vinc')}
    for l in listas:
        for x in l:
            for k in v: v[k][x.get(k) or x.get('pessoa', '').split('#')[0]] += 1
    return v
