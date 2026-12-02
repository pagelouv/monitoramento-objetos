"""
Ponto de entrada: liga apresentacao, dominio, persistencia e integracao.

Exemplos:
    python main.py --fonte 0 --cadastro dados/objetos_exemplo.json
    python main.py --fonte videos/teste.mp4 --tolerancia 5 --classes laptop,mouse,keyboard
"""
import argparse
import logging
import sys
from datetime import datetime, timedelta

from apresentacao import textos
from apresentacao.exibidor import Exibidor
from dominio.gerenciador_objetos import GerenciadorObjetos
from integracao.capturador import Capturador
from integracao.detector_yolo import DetectorYolo
from integracao.processador_assincrono import (CARREGANDO, ENCERRADO,
                                               ProcessadorAssincrono)
from dominio.excecoes import DadoInvalidoException
from persistencia.cadastro_json import carregar_cadastro
from persistencia.registro_eventos import RegistroEventosCSV


def ler_argumentos():
    p = argparse.ArgumentParser(description="Monitoramento de objetos com YOLO")
    p.add_argument("--fonte", default="0", help="índice da câmera ou caminho de vídeo")
    p.add_argument("--cadastro", default="dados/objetos_exemplo.json")
    p.add_argument("--modelo", default="yolov8n.pt")
    p.add_argument("--tolerancia", type=float, default=3.0, help="tolerância inicial em s (RF05)")
    p.add_argument("--confianca", type=float, default=0.5)
    p.add_argument("--classes", default="", help="classes COCO alvo, separadas por vírgula")
    p.add_argument("--eventos", default="eventos.csv")
    p.add_argument("--log", default="monitoramento.log", help="arquivo de log (descartes e falhas)")
    p.add_argument("--limiar", type=float, default=0.12,
                   help="distância máxima (fração da tela) para associar detecção e objeto")
    return p.parse_args()


def main():
    args = ler_argumentos()
    logging.basicConfig(filename=args.log, level=logging.INFO, encoding="utf-8",
                        format="%(asctime)s %(levelname)s %(message)s")
    fonte = int(args.fonte) if args.fonte.isdigit() else args.fonte
    classes = [c.strip() for c in args.classes.split(",") if c.strip()] or None

    gerenciador = GerenciadorObjetos(
        tolerancia=timedelta(seconds=args.tolerancia),
        repositorio_eventos=RegistroEventosCSV(args.eventos),
        limiar_distancia=args.limiar,
    )
    try:
        descartados = carregar_cadastro(args.cadastro, gerenciador)
    except DadoInvalidoException as erro:
        print(f"{textos.ERRO_PREFIXO}{erro}")
        sys.exit(1)
    if descartados:
        print(f"Aviso: {len(descartados)} item(ns) do cadastro descartado(s); veja {args.log}")

    exibidor = Exibidor(args.tolerancia)
    processador = ProcessadorAssincrono(
        criar_capturador=lambda: Capturador(fonte),
        criar_detector=lambda: DetectorYolo(args.modelo, args.confianca, classes),
    )
    processador.start()

    continuar = True
    ultimo_quadro = None
    while continuar:
        gerenciador.definir_tolerancia(timedelta(seconds=exibidor.tolerancia_escolhida_s()))

        resultado = processador.proximo_resultado()
        if resultado is not None:
            frame, deteccoes, caixas = resultado
            gerenciador.processar_frame(deteccoes, datetime.now())
            ultimo_quadro = exibidor.desenhar(frame, gerenciador, caixas)

        if processador.erro:
            quadro = exibidor.quadro_de_mensagem(processador.erro, erro=True)
        elif processador.aviso:
            quadro = exibidor.quadro_de_mensagem(processador.aviso)
        elif processador.estado == CARREGANDO:
            quadro = exibidor.quadro_de_mensagem(textos.CARREGANDO)
        elif ultimo_quadro is not None:
            quadro = ultimo_quadro
        else:
            quadro = exibidor.quadro_de_mensagem(textos.CARREGANDO)

        continuar = exibidor.mostrar(quadro)
        if processador.estado == ENCERRADO and not processador.erro and resultado is None:
            break

    processador.parar()
    exibidor.fechar()
    print(f"Sessão encerrada. Eventos gravados em {args.eventos}")


if __name__ == "__main__":
    main()
