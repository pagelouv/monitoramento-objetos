"""
Execucao assincrona (Etapa 23): captura e inferencia do YOLO rodam em uma
thread de segundo plano; a thread principal (interface) so consome o
resultado mais recente e desenha.

Perda de conexao (Fase 5, Etapa 28): se a fonte e uma camera (ao_vivo) e
ela para de entregar quadros, o processador avisa o usuario, libera a
camera e tenta reconectar ate `tentativas_reconexao` vezes, esperando
`espera_reconexao_s` entre elas. Se nao voltar, comunica o erro final.
Fim de um arquivo de video nao e falha: encerra normalmente.
"""
import logging
import queue
import threading
import time
from typing import Callable

log = logging.getLogger("monitoramento")

CARREGANDO = "carregando"
EXECUTANDO = "executando"
RECONECTANDO = "reconectando"
ENCERRADO = "encerrado"


class ProcessadorAssincrono(threading.Thread):
    def __init__(self, criar_capturador: Callable, criar_detector: Callable):
        super().__init__(daemon=True)
        self._criar_capturador = criar_capturador
        self._criar_detector = criar_detector
        self._resultados: queue.Queue = queue.Queue(maxsize=1)
        self._parar = threading.Event()
        self.estado = CARREGANDO
        self.erro: str | None = None
        self.aviso: str | None = None
        self.historico_avisos: list[str] = []
        self.tentativas_reconexao = 5
        self.espera_reconexao_s = 2.0

    def run(self) -> None:
        capturador = None
        try:
            detector = self._criar_detector()
            capturador = self._criar_capturador()
            self.estado = EXECUTANDO
            while not self._parar.is_set():
                frame = capturador.proximo_frame()
                if frame is None:
                    if not getattr(capturador, "ao_vivo", False):
                        break                      # fim do arquivo de video
                    capturador = self._reconectar(capturador)
                    if capturador is None:
                        break
                    continue
                deteccoes, caixas = detector.detectar(frame)
                self._publicar((frame, deteccoes, caixas))
        except Exception as excecao:  # a interface comunica o erro ao usuario
            log.exception("Falha no processamento em segundo plano")
            self.erro = str(excecao)
        finally:
            if capturador is not None:
                capturador.liberar()
            self.estado = ENCERRADO

    def _reconectar(self, capturador):
        """Retorna um novo capturador, ou None se esgotou as tentativas (erro definido)."""
        capturador.liberar()
        self.estado = RECONECTANDO
        for tentativa in range(1, self.tentativas_reconexao + 1):
            self._avisar(f"Camera desconectada. Tentando reconectar "
                         f"({tentativa}/{self.tentativas_reconexao})...")
            if self._parar.wait(self.espera_reconexao_s):
                return None
            try:
                novo = self._criar_capturador()
            except Exception as excecao:
                log.warning("Reconexao %d falhou: %s", tentativa, excecao)
                continue
            self._avisar(None)
            self.estado = EXECUTANDO
            log.info("Camera reconectada na tentativa %d", tentativa)
            return novo
        self.erro = (f"Camera indisponivel: nao foi possivel reconectar apos "
                     f"{self.tentativas_reconexao} tentativas.")
        return None

    def _avisar(self, mensagem) -> None:
        self.aviso = mensagem
        if mensagem:
            self.historico_avisos.append(mensagem)
            log.warning(mensagem)

    def _publicar(self, resultado) -> None:
        try:
            self._resultados.get_nowait()
        except queue.Empty:
            pass
        self._resultados.put(resultado)

    def proximo_resultado(self, espera_s: float = 0.03):
        try:
            return self._resultados.get(timeout=espera_s)
        except queue.Empty:
            return None

    def parar(self) -> None:
        self._parar.set()
