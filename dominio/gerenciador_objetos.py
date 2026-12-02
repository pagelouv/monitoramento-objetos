from collections import deque
from datetime import datetime, timedelta
from typing import Optional

from dominio.deteccao import Deteccao
from dominio.excecoes import DadoInvalidoException
from dominio.objeto_monitorado import ObjetoMonitorado
from dominio.repositorio_eventos import Evento, RepositorioEventos

# Distância máxima padrão (fração da tela, 0 a 1) para associar detecção
# e objeto cadastrado; ajustável por parâmetro (Etapa 13).
LIMIAR_DISTANCIA = 0.05

# Limite de objetos monitorados simultaneamente (RF03).
LIMITE_OBJETOS = 4


class GerenciadorObjetos:
    """
    Orquestra os objetos monitorados e processa um frame de detecções.
    Contém regra de negócio (limite de objetos, matching, transições de
    estado), por isso pertence ao domínio; só conhece a interface
    RepositorioEventos, nunca o CSV ou outro mecanismo concreto.

    Etapa 12 — estruturas:
      - objetos: dict, pois a operação predominante é localizar por id
        único a cada frame, com até 4 itens (RF03): acesso O(1).
      - eventos: deque usado como fila, inserção no fim e leitura em
        ordem cronológica; volume baixo.

    Etapa 13 — matching por menor distância entre centros, O(n x m) com
    n, m <= 4: custo desprezível para este volume.
    """

    def __init__(self, tolerancia: timedelta,
                 repositorio_eventos: Optional[RepositorioEventos] = None,
                 limiar_distancia: float = LIMIAR_DISTANCIA):
        self._tolerancia = tolerancia
        self._objetos: dict[str, ObjetoMonitorado] = {}
        self._eventos: deque[Evento] = deque()
        self._repositorio_eventos = repositorio_eventos
        self._limiar_distancia = limiar_distancia

    def cadastrar(self, id_objeto: str, nome: str,
                  posicao_ref_x: float, posicao_ref_y: float) -> None:
        """Cadastra um objeto (RF03), até 4 simultâneos, sem ids repetidos."""
        if id_objeto in self._objetos:
            raise DadoInvalidoException("Identificador de objeto ja cadastrado")
        if len(self._objetos) >= LIMITE_OBJETOS:
            raise DadoInvalidoException(
                "Limite de 4 objetos monitorados simultaneamente (RF03)")
        self._objetos[id_objeto] = ObjetoMonitorado(
            id_objeto, nome, posicao_ref_x, posicao_ref_y, self._tolerancia)

    def definir_tolerancia(self, tolerancia: timedelta) -> None:
        """Ajusta a tolerância de todos os objetos (RF05, CA-07)."""
        for objeto in self._objetos.values():
            objeto.definir_tolerancia(tolerancia)
        self._tolerancia = tolerancia

    def processar_frame(self, deteccoes_do_frame: list[Deteccao],
                        instante: datetime) -> None:
        """
        Associa cada detecção ao objeto cadastrado mais próximo (dentro do
        limiar) e atualiza todos os objetos; quem ficou sem detecção é
        tratado como ausente no frame.
        """
        nao_associados = dict(self._objetos)

        for deteccao in deteccoes_do_frame:
            mais_proximo = self._encontrar_mais_proximo(deteccao, nao_associados)
            if mais_proximo is not None:
                self._guardar(mais_proximo.registrar_presenca(instante))
                del nao_associados[mais_proximo.id]

        for objeto in nao_associados.values():
            self._guardar(objeto.registrar_ausencia(instante))

    def _guardar(self, evento: Optional[Evento]) -> None:
        if evento is None:
            return
        self._eventos.append(evento)
        if self._repositorio_eventos is not None:
            self._repositorio_eventos.registrar(evento)

    def _encontrar_mais_proximo(self, deteccao: Deteccao,
                                candidatos: dict[str, ObjetoMonitorado]
                                ) -> Optional[ObjetoMonitorado]:
        mais_proximo = None
        menor_distancia = self._limiar_distancia
        for candidato in candidatos.values():
            distancia = candidato.distancia_ate(deteccao)
            if distancia <= menor_distancia:
                menor_distancia = distancia
                mais_proximo = candidato
        return mais_proximo

    def buscar(self, id_objeto: str) -> Optional[ObjetoMonitorado]:
        return self._objetos.get(id_objeto)

    def listar_objetos(self) -> list[ObjetoMonitorado]:
        return list(self._objetos.values())

    def listar_eventos(self) -> list[Evento]:
        return list(self._eventos)
