class DadoInvalidoException(Exception):
    """
    Sinaliza que um dado recebido pela camada de domínio não atende
    às regras de validade da classe (Etapa 9: convenção de erros).
    Nunca é usada para falhas de câmera/YOLO — essas pertencem às
    camadas de captura/deteccao, não ao domínio.
    """
    pass
