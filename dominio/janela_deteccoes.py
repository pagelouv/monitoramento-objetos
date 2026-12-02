from collections import deque
from datetime import datetime, timedelta

from dominio.excecoes import DadoInvalidoException


class JanelaDeteccoes:
    """
    Janela temporal de detecções de UM objeto (Etapa 12: estrutura = fila).

    Operação predominante: inserir no fim a cada frame e remover do início
    conforme os registros saem do período de tolerância — inserção e
    remoção nas pontas do deque são O(1). Também decide se a ausência
    atual já ultrapassou a tolerância (RF05).
    """

    def __init__(self, tolerancia: timedelta):
        self._tolerancia = self._validar(tolerancia)
        self._instantes_com_deteccao: deque[datetime] = deque()

    @staticmethod
    def _validar(tolerancia: timedelta) -> timedelta:
        if tolerancia is None or tolerancia <= timedelta(0):
            raise DadoInvalidoException("Periodo de tolerancia invalido")
        return tolerancia

    def definir_tolerancia(self, tolerancia: timedelta) -> None:
        """Ajusta a tolerância em execução (CA-07: ajustável pela interface)."""
        self._tolerancia = self._validar(tolerancia)

    def registrar_deteccao(self, instante: datetime) -> None:
        if instante is None:
            raise DadoInvalidoException("Instante invalido")
        self._instantes_com_deteccao.append(instante)
        self._descartar_antigos(instante)

    def ausencia_confirmada(self, agora: datetime) -> bool:
        """True se não há detecção dentro do período de tolerância (RF05)."""
        self._descartar_antigos(agora)
        return len(self._instantes_com_deteccao) == 0

    def _descartar_antigos(self, referencia: datetime) -> None:
        while (self._instantes_com_deteccao
               and referencia - self._instantes_com_deteccao[0] > self._tolerancia):
            self._instantes_com_deteccao.popleft()

    def __len__(self) -> int:
        return len(self._instantes_com_deteccao)
