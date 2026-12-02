"""
Testes de falhas previsíveis (Fase 5, Etapa 28). Os resultados esperados
foram escritos ANTES da execução; o que não passou foi registrado como
defeito no Plano e Resultados de Testes.

CT-F1 perda de conexão da câmera | CT-F2 mensagem malformada (cadastro)
CT-F3 dado fora da faixa         | CT-F4 reinício da origem
"""
import json
import tempfile
import time
import unicodedata
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from dominio.deteccao import Deteccao
from dominio.evento_remocao import EventoRemocao
from dominio.excecoes import DadoInvalidoException
from dominio.gerenciador_objetos import GerenciadorObjetos
from integracao.processador_assincrono import ENCERRADO, ProcessadorAssincrono
from persistencia.cadastro_json import carregar_cadastro
from persistencia.registro_eventos import RegistroEventosCSV


def _sem_acento(texto):
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()


def _passado(s=5):
    return datetime.now() - timedelta(seconds=s)


# ---------------------------------------------------------------- CT-F1
class _Cam:
    """Câmera falsa: entrega n quadros e depois falha (None), como um USB desconectado."""
    ao_vivo = True

    def __init__(self, n):
        self._n, self.liberada = n, False

    def proximo_frame(self):
        if self._n == 0:
            return None
        self._n -= 1
        return "frame"

    def liberar(self):
        self.liberada = True


class _Detector:
    def __init__(self):
        self.quadros = 0

    def detectar(self, frame):
        self.quadros += 1
        return [], []


def _esperar(processador, limite_s=3):
    inicio = time.time()
    while processador.estado != ENCERRADO and time.time() - inicio < limite_s:
        time.sleep(0.01)


class TestPerdaDeConexao(unittest.TestCase):

    def test_camera_volta_o_sistema_reconecta_e_avisa(self):
        # Esperado: avisa o usuário e reconecta; os quadros posteriores são processados.
        cams = iter([_Cam(2), _Cam(2)])
        detector = _Detector()

        def fabrica():
            try:
                return next(cams)
            except StopIteration:
                raise RuntimeError("camera ausente")

        p = ProcessadorAssincrono(fabrica, lambda: detector)
        p.espera_reconexao_s, p.tentativas_reconexao = 0.01, 2
        p.start()
        _esperar(p)
        self.assertEqual(detector.quadros, 4)
        self.assertTrue(any("reconect" in _sem_acento(a) for a in p.historico_avisos))

    def test_camera_nao_volta_erro_final_e_comunicado(self):
        # Esperado: após esgotar as tentativas, erro explícito para o usuário.
        chamadas = []

        def fabrica():
            chamadas.append(1)
            if len(chamadas) == 1:
                return _Cam(1)
            raise RuntimeError("camera ausente")

        p = ProcessadorAssincrono(fabrica, _Detector)
        p.espera_reconexao_s, p.tentativas_reconexao = 0.01, 2
        p.start()
        _esperar(p)
        self.assertIsNotNone(p.erro)
        self.assertIn("camera", _sem_acento(p.erro))   # fonte da janela nao desenha acentos


# ---------------------------------------------------------------- CT-F2
class TestCadastroMalformado(unittest.TestCase):

    def _gerenciador(self):
        return GerenciadorObjetos(timedelta(seconds=3))

    def _arquivo(self, pasta, conteudo):
        caminho = Path(pasta) / "cadastro.json"
        caminho.write_text(conteudo, encoding="utf-8")
        return str(caminho)

    def test_item_incompleto_e_descartado_e_os_demais_sao_carregados(self):
        itens = [
            {"id": "ok-1", "nome": "Monitor", "x": 0.2, "y": 0.3},
            {"id": "sem-x", "nome": "Mouse", "y": 0.7},
            {"id": "ok-2", "nome": "Teclado", "x": 0.5, "y": 0.8},
        ]
        with tempfile.TemporaryDirectory() as pasta:
            g = self._gerenciador()
            with self.assertLogs("monitoramento", level="WARNING"):
                descartados = carregar_cadastro(self._arquivo(pasta, json.dumps(itens)), g)
        self.assertEqual([o.id for o in g.listar_objetos()], ["ok-1", "ok-2"])
        self.assertEqual(len(descartados), 1)

    def test_json_truncado_gera_erro_claro(self):
        with tempfile.TemporaryDirectory() as pasta:
            with self.assertRaises(DadoInvalidoException):
                carregar_cadastro(self._arquivo(pasta, '[{"id": "a", "nome"'), self._gerenciador())


# ---------------------------------------------------------------- CT-F3
class TestDadoForaDaFaixa(unittest.TestCase):

    def test_deteccao_fora_da_tela_e_rejeitada(self):
        for x, y in [(1.7, 0.5), (-0.2, 0.5), (0.5, 9.0), (float("nan"), 0.5)]:
            with self.assertRaises(DadoInvalidoException, msg=f"({x},{y})"):
                Deteccao(x, y, _passado(1))

    def test_posicao_de_referencia_fora_da_tela_e_rejeitada_no_cadastro(self):
        g = GerenciadorObjetos(timedelta(seconds=3))
        with self.assertRaises(DadoInvalidoException):
            g.cadastrar("m1", "Mouse", 2.5, 0.5)


# ---------------------------------------------------------------- CT-F4
class TestReinicio(unittest.TestCase):

    def test_reabrir_o_arquivo_nao_duplica_nem_perde_eventos(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = str(Path(pasta) / "e.csv")
            RegistroEventosCSV(caminho).registrar(EventoRemocao("a", _passado(9)))
            RegistroEventosCSV(caminho).registrar(EventoRemocao("b", _passado(4)))
            eventos = RegistroEventosCSV(caminho).listar()
            self.assertEqual([e.id_objeto for e in eventos], ["a", "b"])
            linhas = Path(caminho).read_text(encoding="utf-8").splitlines()
            self.assertEqual(linhas.count("id_objeto,instante,tipo"), 1)

    def test_linha_truncada_por_queda_de_energia_e_ignorada(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = str(Path(pasta) / "e.csv")
            RegistroEventosCSV(caminho).registrar(EventoRemocao("a", _passado(9)))
            with open(caminho, "a", encoding="utf-8") as f:
                f.write("b,2026-11-2")          # gravação interrompida no meio
            with self.assertLogs("monitoramento", level="WARNING"):
                eventos = RegistroEventosCSV(caminho).listar()
            self.assertEqual([e.id_objeto for e in eventos], ["a"])


if __name__ == "__main__":
    unittest.main()
