"""
Camada de captura — Termo de Referência, escopo incluído: "Captura de vídeo
através de câmera ou arquivo de vídeo". Não conhece YOLO nem o domínio;
sua única responsabilidade é entregar frames.
"""
import platform

import cv2


class Capturador:
    def __init__(self, fonte):
        """
        fonte: índice inteiro da câmera (ex.: 0) ou caminho de um arquivo
        de vídeo (ex.: "videos/teste.mp4").
        """
        self.ao_vivo = isinstance(fonte, int)
        if isinstance(fonte, int) and platform.system() == "Windows":
            # No Windows o backend padrão (MSMF) falha em achar a câmera
            # em várias máquinas; CAP_DSHOW é bem mais confiável aqui.
            self._captura = cv2.VideoCapture(fonte, cv2.CAP_DSHOW)
        else:
            self._captura = cv2.VideoCapture(fonte)

        if not self._captura.isOpened():
            raise RuntimeError(f"Não foi possível abrir a fonte de vídeo: {fonte}")

    def proximo_frame(self):
        """Retorna o próximo frame (numpy array BGR) ou None se acabou/falhou."""
        ok, frame = self._captura.read()
        return frame if ok else None

    def liberar(self):
        self._captura.release()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.liberar()
