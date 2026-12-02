from datetime import datetime, timedelta
from typing import Optional

from dominio.deteccao import Deteccao
from dominio.estado_presenca import EstadoPresenca
from dominio.evento_remocao import EventoRemocao
from dominio.evento_retorno import EventoRetorno
from dominio.excecoes import DadoInvalidoException
from dominio.janela_deteccoes import JanelaDeteccoes


class ObjetoMonitorado:
    """
    Objeto cadastrado para monitoramento (RF02, RF03).

    Mantém o próprio estado de presença (Etapa 12: atributo, não coleção
    separada) e a própria janela temporal de detecções (RF05). Não conhece
    câmera, YOLO, arquivo nem tela. Responsabilidade única: acompanhar a
    presença de um objeto ao longo do tempo.
    """

    def __init__(self, id_objeto: str, nome: str,
                 posicao_ref_x: float, posicao_ref_y: float,
                 tolerancia: timedelta):
        if not id_objeto or not id_objeto.strip():
            raise DadoInvalidoException("Identificador do objeto invalido")
        if not nome or not nome.strip():
            raise DadoInvalidoException("Nome do objeto invalido")

        for coord in (posicao_ref_x, posicao_ref_y):
            if not isinstance(coord, (int, float)) or not 0.0 <= coord <= 1.0:
                raise DadoInvalidoException("Posicao de referencia fora da faixa 0 a 1")
        self.id = id_objeto
        self.nome = nome
        self.posicao_ref_x = posicao_ref_x
        self.posicao_ref_y = posicao_ref_y
        self._janela = JanelaDeteccoes(tolerancia)
        self.estado = EstadoPresenca.PRESENTE

    def distancia_ate(self, deteccao: Deteccao) -> float:
        """Distância da posição de referência até uma detecção (Etapa 13)."""
        return deteccao.distancia_ate(self.posicao_ref_x, self.posicao_ref_y)

    def definir_tolerancia(self, tolerancia: timedelta) -> None:
        self._janela.definir_tolerancia(tolerancia)

    def registrar_presenca(self, instante: datetime) -> Optional[EventoRetorno]:
        """
        Chamado quando uma detecção foi associada a este objeto no frame.
        Retorna o EventoRetorno se o objeto estava REMOVIDO; senão, None.
        """
        estava_removido = self.estado == EstadoPresenca.REMOVIDO
        self._janela.registrar_deteccao(instante)
        self.estado = EstadoPresenca.PRESENTE
        return EventoRetorno(self.id, instante) if estava_removido else None

    def registrar_ausencia(self, instante: datetime) -> Optional[EventoRemocao]:
        """
        Chamado quando nenhuma detecção foi associada ao objeto no frame.
        Dentro da tolerância o estado é AUSENTE_EM_AVALIACAO (oclusão
        momentânea); acima dela a remoção é confirmada uma única vez
        (RF05/RF06) e o EventoRemocao é retornado.
        """
        if self._janela.ausencia_confirmada(instante):
            if self.estado != EstadoPresenca.REMOVIDO:
                self.estado = EstadoPresenca.REMOVIDO
                return EventoRemocao(self.id, instante)
        else:
            self.estado = EstadoPresenca.AUSENTE_EM_AVALIACAO
        return None
