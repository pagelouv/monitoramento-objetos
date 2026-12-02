"""
Demonstração do fluxo: cadastra objetos, simula frames com e sem
detecção, e mostra a confirmação de remoção após o período de tolerância.
"""
from datetime import datetime, timedelta

from dominio.deteccao import Deteccao
from dominio.gerenciador_objetos import GerenciadorObjetos


def main():
    gerenciador = GerenciadorObjetos(tolerancia=timedelta(seconds=3))
    gerenciador.cadastrar("mon-01", "Monitor", 0.20, 0.30)
    gerenciador.cadastrar("mouse-01", "Mouse", 0.60, 0.70)

    # t0 no passado para que todos os instantes simulados sejam <= agora
    # (a validação de Deteccao/EventoRemocao rejeita instantes futuros).
    t0 = datetime.now() - timedelta(seconds=10)

    # Frame 1: ambos detectados.
    gerenciador.processar_frame(
        [Deteccao(0.20, 0.30, t0), Deteccao(0.60, 0.70, t0)], t0)

    # Frames seguintes: "mouse-01" some da cena por mais tempo que a tolerância.
    for i in range(1, 6):
        instante = t0 + timedelta(seconds=i)
        gerenciador.processar_frame([Deteccao(0.20, 0.30, instante)], instante)

    eventos = gerenciador.listar_eventos()
    print(f"Eventos registrados: {len(eventos)}")
    for evento in eventos:
        print(evento)


if __name__ == "__main__":
    main()
