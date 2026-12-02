from dataclasses import dataclass
from datetime import datetime
import math

from dominio.excecoes import DadoInvalidoException


@dataclass(frozen=True)
class Deteccao:
    """
    Uma detecção pontual reportada pela camada de deteccao (YOLO) para um
    frame. O domínio não conhece o YOLO nem a câmera: recebe apenas estes
    dados já extraídos (Etapa 14 — "a classe não conhece tela, banco de
    dados nem rede").
    """
    centro_x: float
    centro_y: float
    instante: datetime

    def __post_init__(self):
        if self.instante is None or self.instante > datetime.now():
            raise DadoInvalidoException("Instante da deteccao invalido")
        for nome, valor in (("centro_x", self.centro_x), ("centro_y", self.centro_y)):
            if not math.isfinite(valor) or not 0.0 <= valor <= 1.0:
                raise DadoInvalidoException(
                    f"{nome} fora da faixa 0 a 1 (contrato de integracao v1.0): {valor}")

    def distancia_ate(self, x: float, y: float) -> float:
        """Distância euclidiana até outro ponto — usada no matching (Etapa 13)."""
        return math.dist((self.centro_x, self.centro_y), (x, y))
