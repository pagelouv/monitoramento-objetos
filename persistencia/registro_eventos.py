"""
Persistência dos eventos (RF06) em CSV, realizando o contrato
RepositorioEventos declarado no domínio (Etapa 17). Quem usa esta classe
depende só da interface.

Esquema (arquivo CSV, cabeçalho fixo): id_objeto, instante (ISO 8601), tipo
("remocao" ou "retorno"). Cada evento é gravado e descarregado em disco
no ato do registro, antes de qualquer outro processamento.
"""
import csv
import logging
from datetime import datetime
from pathlib import Path

from dominio.evento_remocao import EventoRemocao
from dominio.evento_retorno import EventoRetorno
from dominio.excecoes import DadoInvalidoException
from dominio.repositorio_eventos import Evento, RepositorioEventos

log = logging.getLogger("monitoramento")

CABECALHO = ["id_objeto", "instante", "tipo"]
_TIPOS = {"remocao": EventoRemocao, "retorno": EventoRetorno}


class RegistroEventosCSV(RepositorioEventos):

    def __init__(self, caminho: str = "eventos.csv"):
        self._caminho = Path(caminho)
        if not self._caminho.exists():
            with open(self._caminho, "w", newline="", encoding="utf-8") as arquivo:
                csv.writer(arquivo).writerow(CABECALHO)

    def registrar(self, evento: Evento) -> None:
        tipo = "remocao" if isinstance(evento, EventoRemocao) else "retorno"
        with open(self._caminho, "a", newline="", encoding="utf-8") as arquivo:
            csv.writer(arquivo).writerow(
                [evento.id_objeto, evento.instante.isoformat(), tipo])

    def listar(self) -> list[Evento]:
        """Le os eventos; linha incompleta ou invalida (ex.: queda de energia
        durante a gravacao) e descartada e registrada no log, sem perder as demais."""
        eventos: list[Evento] = []
        with open(self._caminho, "r", newline="", encoding="utf-8") as arquivo:
            for numero, linha in enumerate(csv.DictReader(arquivo), start=2):
                try:
                    classe = _TIPOS[linha.get("tipo") or "remocao"]
                    eventos.append(classe(linha["id_objeto"],
                                          datetime.fromisoformat(linha["instante"])))
                except (KeyError, TypeError, ValueError, DadoInvalidoException) as erro:
                    log.warning("Eventos: linha %d descartada (%s): %r", numero, erro, linha)
        return eventos


# Nome usado na Fase 2, mantido como sinônimo.
RegistroEventos = RegistroEventosCSV
