"""
Conversao da saida do YOLO para o objeto de dominio Deteccao, conforme o
contrato de integracao v1.0. Funcao pura (sem YOLO, sem video), por isso
testavel. Detecao invalida e descartada e registrada no log; nunca derruba
o processamento dos demais quadros.
"""
import logging
from datetime import datetime
from typing import Optional

from dominio.deteccao import Deteccao
from dominio.excecoes import DadoInvalidoException

log = logging.getLogger("monitoramento")


def caixa_para_deteccao(x1: float, y1: float, x2: float, y2: float,
                        largura: int, altura: int, instante: datetime) -> Optional[Deteccao]:
    if largura <= 0 or altura <= 0:
        log.warning("Deteccao descartada: dimensoes de quadro invalidas (%s x %s)", largura, altura)
        return None
    try:
        return Deteccao(((x1 + x2) / 2) / largura, ((y1 + y2) / 2) / altura, instante)
    except DadoInvalidoException as erro:
        log.warning("Deteccao descartada (%s): caixa=(%s,%s,%s,%s)", erro, x1, y1, x2, y2)
        return None
