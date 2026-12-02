"""
Relatório de medição da Etapa 13: compara duas formas de associar as
detecções de um frame aos objetos cadastrados.

  A) varredura gulosa (implementada em GerenciadorObjetos): para cada
     detecção, percorre os candidatos ainda livres e escolhe o mais próximo.
  B) ordenação global: calcula todas as distâncias n x m, ordena e atribui
     do par mais próximo para o mais distante.

Métricas: avaliações de distância por frame e tempo mediano por frame.
Uso:  python -m validacao.medir_matching
"""
import math
import random
import statistics
import time

LIMIAR = 0.12


def _distancia(a, b, contador):
    contador[0] += 1
    return math.dist(a, b)


def varredura_gulosa(objetos, deteccoes, contador):
    livres = dict(enumerate(objetos))
    associados = 0
    for det in deteccoes:
        melhor, menor = None, LIMIAR
        for i, obj in livres.items():
            d = _distancia(obj, det, contador)
            if d <= menor:
                melhor, menor = i, d
        if melhor is not None:
            del livres[melhor]
            associados += 1
    return associados


def ordenacao_global(objetos, deteccoes, contador):
    pares = sorted((_distancia(o, d, contador), i, j)
                   for i, o in enumerate(objetos) for j, d in enumerate(deteccoes))
    usados_o, usados_d, associados = set(), set(), 0
    for dist, i, j in pares:
        if dist > LIMIAR:
            break
        if i not in usados_o and j not in usados_d:
            usados_o.add(i)
            usados_d.add(j)
            associados += 1
    return associados


def medir(metodo, n, m, repeticoes=2000):
    random.seed(7)
    objetos = [(random.random(), random.random()) for _ in range(n)]
    deteccoes = [(x + random.uniform(-0.03, 0.03), y + random.uniform(-0.03, 0.03))
                 for x, y in objetos][:m]
    deteccoes += [(random.random(), random.random()) for _ in range(max(0, m - n))]
    contador = [0]
    metodo(objetos, deteccoes, contador)
    avaliacoes = contador[0]
    tempos = []
    for _ in range(repeticoes):
        inicio = time.perf_counter()
        metodo(objetos, deteccoes, [0])
        tempos.append((time.perf_counter() - inicio) * 1e6)
    return avaliacoes, statistics.median(tempos)


def main():
    print(f"{'objetos':>8} {'deteccoes':>10} {'metodo':<18} {'avaliacoes':>11} {'us/frame':>9}")
    for n, m in [(1, 1), (4, 4), (4, 20), (4, 100)]:
        for nome, metodo in [("varredura gulosa", varredura_gulosa),
                             ("ordenacao global", ordenacao_global)]:
            avaliacoes, us = medir(metodo, n, m)
            print(f"{n:>8} {m:>10} {nome:<18} {avaliacoes:>11} {us:>9.1f}")


if __name__ == "__main__":
    main()
