"""
Métricas de validação sobre vídeo anotado (Etapa 25, visão computacional).
Funções puras, sem YOLO nem vídeo, para poderem ser testadas.

CA-04: sobre o vídeo de validação, no máximo 5% de falsos alertas,
medidos sobre as oclusões momentâneas anotadas (amostra inicial: 20).
CA-03: remoção real acima da tolerância gera evento com objeto e instante.
"""


def avaliar_remocoes(detectadas, remocoes_reais, total_oclusoes, margem_s=2.0):
    """
    detectadas / remocoes_reais: listas de (id_objeto, instante_em_segundos).
    Uma detecção é verdadeira se casa com uma remoção real do mesmo objeto
    dentro de `margem_s` (tolerância + atraso da confirmação deve caber nela).
    Falso alerta = remoção detectada sem remoção real correspondente.
    taxa_falsos_alertas = falsos alertas / total de oclusões anotadas.
    """
    pendentes = list(remocoes_reais)
    verdadeiros = 0
    falsos = 0
    for id_obj, t in detectadas:
        par = next((r for r in pendentes
                    if r[0] == id_obj and abs(r[1] - t) <= margem_s), None)
        if par is None:
            falsos += 1
        else:
            pendentes.remove(par)
            verdadeiros += 1
    taxa = (falsos / total_oclusoes) if total_oclusoes else 0.0
    return {
        "remocoes_reais": len(remocoes_reais),
        "verdadeiros": verdadeiros,
        "falsos_alertas": falsos,
        "remocoes_perdidas": len(pendentes),
        "total_oclusoes": total_oclusoes,
        "taxa_falsos_alertas": taxa,
    }


def fps_medio(quadros: int, segundos: float) -> float:
    return quadros / segundos if segundos > 0 else 0.0
