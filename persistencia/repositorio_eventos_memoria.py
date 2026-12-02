"""
Realização em memória do contrato RepositorioEventos (Etapas 17 e 18):
usada nos testes do domínio, sem arquivo, sem banco e sem rede.
"""
from dominio.repositorio_eventos import Evento, RepositorioEventos


class RepositorioEventosMemoria(RepositorioEventos):

    def __init__(self):
        self._eventos: list[Evento] = []

    def registrar(self, evento: Evento) -> None:
        self._eventos.append(evento)

    def listar(self) -> list[Evento]:
        return list(self._eventos)
