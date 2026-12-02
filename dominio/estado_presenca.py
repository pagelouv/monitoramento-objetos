from enum import Enum, auto


class EstadoPresenca(Enum):
    """
    Estados possíveis de um objeto monitorado (Etapa 14 — máquina de estados
    exigida pelo Termo de Referência, seção 2.2, e por RF05).

    PRESENTE              -> objeto detectado no frame atual
    AUSENTE_EM_AVALIACAO  -> não detectado, mas ainda dentro do período de tolerância
    REMOVIDO              -> ausência confirmada após o período de tolerância (RF06)
    """
    PRESENTE = auto()
    AUSENTE_EM_AVALIACAO = auto()
    REMOVIDO = auto()
