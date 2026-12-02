"""
Executa o pipeline real (OpenCV + YOLO + domínio) sobre um vídeo anotado e
gera o relatório de CA-04 (falsos alertas) e CA-06 (quadros por segundo).

Arquivo de anotação (JSON), com o tempo em segundos de vídeo:
{
  "total_oclusoes": 20,
  "remocoes": [ {"id": "mouse-01", "t_s": 42.0} ]
}

Uso (na raiz do projeto):
    python -m validacao.executar_validacao --video videos/validacao.mp4 \
        --anotacoes dados/anotacoes_validacao.json --tolerancia 3 \
        --classes laptop,mouse,keyboard --fps-minimo 5

O tempo do domínio é simulado a partir do número do quadro e do FPS do
vídeo, então a validação não depende da velocidade da máquina.
"""
import argparse
import json
import time
from datetime import datetime, timedelta
from pathlib import Path

import cv2

from dominio.evento_remocao import EventoRemocao
from dominio.gerenciador_objetos import GerenciadorObjetos
from integracao.detector_yolo import DetectorYolo
from persistencia.cadastro_json import carregar_cadastro
from persistencia.repositorio_eventos_memoria import RepositorioEventosMemoria
from validacao.metricas import avaliar_remocoes, fps_medio


def executar(args) -> dict:
    anot = json.loads(Path(args.anotacoes).read_text(encoding="utf-8"))
    video = cv2.VideoCapture(args.video)
    if not video.isOpened():
        raise RuntimeError(f"Não foi possível abrir o vídeo: {args.video}")
    fps_video = video.get(cv2.CAP_PROP_FPS) or 30.0
    total_quadros = int(video.get(cv2.CAP_PROP_FRAME_COUNT))

    repositorio = RepositorioEventosMemoria()
    gerenciador = GerenciadorObjetos(timedelta(seconds=args.tolerancia),
                                     repositorio, args.limiar)
    carregar_cadastro(args.cadastro, gerenciador)
    classes = [c.strip() for c in args.classes.split(",") if c.strip()] or None
    detector = DetectorYolo(args.modelo, args.confianca, classes)

    inicio_simulado = datetime.now() - timedelta(seconds=total_quadros / fps_video + 5)
    lidos, inicio = 0, time.perf_counter()
    while True:
        ok, frame = video.read()
        if not ok:
            break
        deteccoes, _ = detector.detectar(frame)
        instante = inicio_simulado + timedelta(seconds=lidos / fps_video)
        gerenciador.processar_frame(deteccoes, instante)
        lidos += 1
    duracao = time.perf_counter() - inicio
    video.release()

    detectadas = [(e.id_objeto, (e.instante - inicio_simulado).total_seconds())
                  for e in repositorio.listar() if isinstance(e, EventoRemocao)]
    reais = [(r["id"], r["t_s"]) for r in anot["remocoes"]]
    resultado = avaliar_remocoes(detectadas, reais, anot["total_oclusoes"], args.margem)
    resultado["fps_medio"] = fps_medio(lidos, duracao)
    resultado["quadros_processados"] = lidos
    resultado["ca04_atendido"] = resultado["taxa_falsos_alertas"] <= 0.05
    if args.fps_minimo is not None:
        resultado["ca06_atendido"] = resultado["fps_medio"] >= args.fps_minimo
    return resultado


def _versoes() -> dict:
    """Versoes usadas na medicao, para o registro de evidencias."""
    import platform
    import sys
    versoes = {"python": sys.version.split()[0], "sistema": platform.platform(),
               "processador": platform.processor() or platform.machine(), "opencv": cv2.__version__}
    try:
        import ultralytics
        versoes["ultralytics"] = ultralytics.__version__
    except ImportError:
        versoes["ultralytics"] = "nao instalado"
    return versoes


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--video", required=True)
    p.add_argument("--anotacoes", required=True)
    p.add_argument("--cadastro", default="dados/objetos_exemplo.json")
    p.add_argument("--modelo", default="yolov8n.pt")
    p.add_argument("--tolerancia", type=float, default=3.0)
    p.add_argument("--confianca", type=float, default=0.5)
    p.add_argument("--classes", default="")
    p.add_argument("--limiar", type=float, default=0.12)
    p.add_argument("--margem", type=float, default=2.0, help="margem de casamento (s)")
    p.add_argument("--fps-minimo", type=float, default=None,
                   help="mínimo de FPS exigido (CA-06); sem valor, só reporta a medição")
    p.add_argument("--saida", default="relatorio_validacao.json")
    args = p.parse_args()

    resultado = executar(args)
    resultado["ambiente"] = _versoes()
    Path(args.saida).write_text(json.dumps(resultado, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(resultado, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
