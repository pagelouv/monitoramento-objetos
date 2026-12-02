"""
Leitura do cadastro de objetos monitorados (RF03), conforme o contrato de
integracao v1.0 (CONTRATO_INTEGRACAO.md, interface I2).

Regras de validacao no receptor:
  1. O arquivo deve ser um JSON valido cuja raiz e uma lista; caso contrario
     a leitura falha com DadoInvalidoException e mensagem clara.
  2. Cada item precisa de id (texto), nome (texto), x e y (numeros de 0 a 1).
     Item invalido e DESCARTADO e registrado no log; os demais sao carregados.
  3. Item recusado pelo dominio (id repetido, limite de 4 objetos) tambem e
     descartado e registrado.
"""
import json
import logging
from pathlib import Path

from dominio.excecoes import DadoInvalidoException
from dominio.gerenciador_objetos import GerenciadorObjetos

log = logging.getLogger("monitoramento")

_CAMPOS = ("id", "nome", "x", "y")


def carregar_cadastro(caminho_json: str, gerenciador: GerenciadorObjetos) -> list[dict]:
    """Carrega o cadastro e devolve a lista de itens descartados (com o motivo)."""
    try:
        dados = json.loads(Path(caminho_json).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise DadoInvalidoException(f"Arquivo de cadastro nao encontrado: {caminho_json}")
    except json.JSONDecodeError as erro:
        raise DadoInvalidoException(f"Cadastro com JSON invalido ({caminho_json}): {erro}")
    if not isinstance(dados, list):
        raise DadoInvalidoException("Cadastro invalido: a raiz do JSON deve ser uma lista de objetos")

    descartados = []
    for posicao, item in enumerate(dados, start=1):
        try:
            faltando = [c for c in _CAMPOS if not isinstance(item, dict) or c not in item]
            if faltando:
                raise DadoInvalidoException(f"campos ausentes: {', '.join(faltando)}")
            gerenciador.cadastrar(item["id"], item["nome"], item["x"], item["y"])
        except DadoInvalidoException as erro:
            log.warning("Cadastro: item %d descartado (%s): %r", posicao, erro, item)
            descartados.append({"posicao": posicao, "motivo": str(erro), "item": item})
    return descartados
