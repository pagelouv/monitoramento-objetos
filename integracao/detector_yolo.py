"""
Camada de deteccao — integra o modelo YOLO já treinado (Termo de Referência:
"não será desenvolvido um novo modelo de inteligência artificial").
Converte a saída do YOLO em objetos de domínio (Deteccao), com coordenadas
normalizadas (0 a 1), para que o domínio não dependa da resolução do vídeo.

Requer o pacote "ultralytics" (pip install ultralytics) e os pesos do
modelo (baixados automaticamente por ele na primeira execução, com
internet disponível).
"""
from datetime import datetime
from typing import Iterable, Optional

from dominio.deteccao import Deteccao
from integracao.conversor import caixa_para_deteccao


class DetectorYolo:
    def __init__(self, caminho_modelo: str = "yolov8n.pt",
                 confianca_minima: float = 0.5,
                 classes_alvo: Optional[Iterable[str]] = None):
        """
        caminho_modelo: arquivo de pesos do YOLO (ex.: "yolov8n.pt").
        confianca_minima: descarta detecções abaixo deste score (CA-04:
            reduzir falsos alertas também passa por um bom limiar aqui).
        classes_alvo: nomes das classes COCO relevantes para o projeto
            (ex.: {"laptop", "mouse", "keyboard"}); None mantém todas.
        """
        from ultralytics import YOLO  # import tardio: só exige a lib se este detector for usado
        self._modelo = YOLO(caminho_modelo)
        self._confianca_minima = confianca_minima
        self._classes_alvo = set(classes_alvo) if classes_alvo else None

    def detectar(self, frame) -> tuple[list[Deteccao], list[dict]]:
        """
        Roda a inferência em um frame. Retorna:
          - deteccoes: lista de Deteccao (domínio), usadas no matching.
          - caixas_brutas: lista de dicts {x1,y1,x2,y2,classe,confianca}
            em pixels, só para desenhar na tela e ajudar a debugar o que
            o YOLO está de fato enxergando.
        """
        altura, largura = frame.shape[0], frame.shape[1]
        resultado = self._modelo.predict(frame, verbose=False)[0]
        instante = datetime.now()

        deteccoes: list[Deteccao] = []
        caixas_brutas: list[dict] = []

        for caixa in resultado.boxes:
            confianca = float(caixa.conf[0])
            if confianca < self._confianca_minima:
                continue

            nome_classe = resultado.names[int(caixa.cls[0])]
            if self._classes_alvo and nome_classe not in self._classes_alvo:
                continue

            x1, y1, x2, y2 = caixa.xyxy[0].tolist()
            deteccao = caixa_para_deteccao(x1, y1, x2, y2, largura, altura, instante)
            if deteccao is None:
                continue
            deteccoes.append(deteccao)
            caixas_brutas.append({
                "x1": int(x1), "y1": int(y1), "x2": int(x2), "y2": int(y2),
                "classe": nome_classe, "confianca": confianca,
            })

        return deteccoes, caixas_brutas
