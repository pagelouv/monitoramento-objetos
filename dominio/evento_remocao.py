from dataclasses import dataclass
from datetime import datetime

from dominio.excecoes import DadoInvalidoException


@dataclass(frozen=True)
class EventoRemocao:
    """
    Registro de uma remoção confirmada de um objeto monitorado (RF06).
    Responsabilidade única: registrar um evento de remoção confirmado.
    A classe nasce válida e não muda de estado (frozen dataclass).
    """
    id_objeto: str
    instante: datetime

    def __post_init__(self):
        if not self.id_objeto or not self.id_objeto.strip():
            raise DadoInvalidoException("Identificador do objeto invalido")
        if self.instante is None or self.instante > datetime.now():
            raise DadoInvalidoException("Instante invalido")

    def __str__(self) -> str:
        return f"Remocao[{self.id_objeto} em {self.instante}]"
