from dataclasses import dataclass
from datetime import datetime

from dominio.excecoes import DadoInvalidoException


@dataclass(frozen=True)
class EventoRetorno:
    """
    Registro do retorno de um objeto que havia sido removido (escopo da
    Definição do Projeto, seção 2.2: "eventos de remoção e retorno").
    Responsabilidade única: registrar um retorno confirmado.
    """
    id_objeto: str
    instante: datetime

    def __post_init__(self):
        if not self.id_objeto or not self.id_objeto.strip():
            raise DadoInvalidoException("Identificador do objeto invalido")
        if self.instante is None or self.instante > datetime.now():
            raise DadoInvalidoException("Instante invalido")

    def __str__(self) -> str:
        return f"Retorno[{self.id_objeto} em {self.instante}]"
