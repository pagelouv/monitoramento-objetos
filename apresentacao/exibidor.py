"""
Camada de apresentação — Termo de Referência: "Visualização do vídeo,
objetos detectados, estados e eventos em uma interface". Só desenha o
que o domínio já decidiu e coleta o ajuste de tolerância (CA-07); não
contém nenhuma regra de negócio.

Tela única (mapa de navegação): Monitoramento. Caminho de retorno: tecla
'q' ou fechar a janela encerra a sessão sem prender o usuário.
"""
import cv2
import numpy as np

from apresentacao import textos
from dominio.estado_presenca import EstadoPresenca
from dominio.evento_remocao import EventoRemocao
from dominio.gerenciador_objetos import GerenciadorObjetos

_COR_POR_ESTADO = {
    EstadoPresenca.PRESENTE: (0, 200, 0),
    EstadoPresenca.AUSENTE_EM_AVALIACAO: (0, 200, 255),
    EstadoPresenca.REMOVIDO: (0, 0, 255),
}
_TOLERANCIA_MAXIMA_S = 30


class Exibidor:
    def __init__(self, tolerancia_inicial_s: float = 3.0):
        cv2.namedWindow(textos.TITULO_JANELA)
        cv2.createTrackbar(textos.CONTROLE_TOLERANCIA, textos.TITULO_JANELA,
                           int(tolerancia_inicial_s), _TOLERANCIA_MAXIMA_S,
                           lambda _valor: None)

    def tolerancia_escolhida_s(self) -> int:
        """Valor do controle de tolerância (mínimo de 1 s)."""
        valor = cv2.getTrackbarPos(textos.CONTROLE_TOLERANCIA, textos.TITULO_JANELA)
        return max(1, valor)

    @staticmethod
    def _escala(frame) -> float:
        # Dimensões relativas: fonte e espaçamento acompanham a altura do frame.
        return frame.shape[0] / 480.0

    def desenhar(self, frame, gerenciador: GerenciadorObjetos, caixas_brutas=None):
        """Desenha caixas do YOLO, pontos de referência, estados e último evento."""
        saida = frame.copy()
        altura, largura = saida.shape[:2]
        escala = self._escala(saida)
        fonte = cv2.FONT_HERSHEY_SIMPLEX
        espessura = max(1, round(escala * 2))

        for caixa in (caixas_brutas or []):
            cv2.rectangle(saida, (caixa["x1"], caixa["y1"]),
                          (caixa["x2"], caixa["y2"]), (0, 255, 255), 1)
            rotulo = f'{caixa["classe"]} {caixa["confianca"]:.2f}'
            cv2.putText(saida, rotulo, (caixa["x1"], max(caixa["y1"] - 5, 10)),
                        fonte, 0.45 * escala, (0, 255, 255), 1)

        linha_y = int(30 * escala)
        for objeto in gerenciador.listar_objetos():
            px = int(objeto.posicao_ref_x * largura)
            py = int(objeto.posicao_ref_y * altura)
            cv2.circle(saida, (px, py), max(3, int(6 * escala)), (255, 128, 0), -1)
            cv2.putText(saida, objeto.nome, (px + int(8 * escala), py),
                        fonte, 0.45 * escala, (255, 128, 0), 1)

            cor = _COR_POR_ESTADO[objeto.estado]
            cv2.putText(saida, f"{objeto.nome}: {objeto.estado.name}",
                        (10, linha_y), fonte, 0.6 * escala, cor, espessura)
            linha_y += int(25 * escala)

        eventos = gerenciador.listar_eventos()
        if eventos:
            ultimo = eventos[-1]
            tipo = textos.TIPO_REMOCAO if isinstance(ultimo, EventoRemocao) else textos.TIPO_RETORNO
            cv2.putText(saida, textos.ULTIMO_EVENTO.format(tipo=tipo, objeto=ultimo.id_objeto),
                        (10, altura - int(15 * escala)), fonte, 0.6 * escala,
                        (0, 0, 255), espessura)
        return saida

    def quadro_de_mensagem(self, mensagem: str, erro: bool = False, largura: int = 640, altura: int = 480):
        """Tela de status (carregando / erro), comunicada ao usuário na própria janela."""
        quadro = np.zeros((altura, largura, 3), dtype=np.uint8)
        texto = (textos.ERRO_PREFIXO + mensagem) if erro else mensagem
        cor = (0, 0, 255) if erro else (255, 255, 255)
        escala = altura / 480.0
        y = int(altura * 0.45)
        for trecho in _quebrar(texto, 48):
            cv2.putText(quadro, trecho, (int(20 * escala), y),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6 * escala, cor, 1)
            y += int(28 * escala)
        cv2.putText(quadro, textos.AJUDA_SAIR, (int(20 * escala), altura - int(15 * escala)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5 * escala, (180, 180, 180), 1)
        return quadro

    def mostrar(self, frame) -> bool:
        """Exibe o frame. Retorna False se o usuário pediu para sair ('q' ou janela fechada)."""
        cv2.imshow(textos.TITULO_JANELA, frame)
        tecla = cv2.waitKey(1) & 0xFF
        janela_aberta = cv2.getWindowProperty(textos.TITULO_JANELA, cv2.WND_PROP_VISIBLE) >= 1
        return tecla != ord("q") and janela_aberta

    def fechar(self):
        cv2.destroyAllWindows()


def _quebrar(texto: str, largura: int) -> list[str]:
    palavras, linhas, atual = texto.split(), [], ""
    for palavra in palavras:
        if len(atual) + len(palavra) + 1 > largura and atual:
            linhas.append(atual)
            atual = palavra
        else:
            atual = f"{atual} {palavra}".strip()
    return linhas + ([atual] if atual else [])
