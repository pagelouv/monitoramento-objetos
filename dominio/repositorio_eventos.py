"""
Contrato entre o domínio e a persistência (Etapa 17, Fase 3).

A interface pertence ao domínio: é ele quem declara do que precisa, e a
camada de persistência quem a implementa. Trocar a implementação (CSV,
memória, banco) não exige alterar o domínio.
"""
from abc import ABC, abstractmethod
from typing import Union

from dominio.evento_remocao import EventoRemocao
from dominio.evento_retorno import EventoRetorno

Evento = Union[EventoRemocao, EventoRetorno]


class RepositorioEventos(ABC):

    @abstractmethod
    def registrar(self, evento: Evento) -> None:
        """Persiste um evento de remoção ou de retorno (RF06)."""

    @abstractmethod
    def listar(self) -> list[Evento]:
        """Retorna os eventos já registrados, em ordem cronológica."""
