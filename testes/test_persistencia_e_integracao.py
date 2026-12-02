"""
Testes do contrato de persistência (Etapa 22) e da execução assíncrona
(Etapa 23), usando dublês: nenhuma câmera nem YOLO é necessário.
"""
import tempfile
import time
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from dominio.evento_remocao import EventoRemocao
from dominio.evento_retorno import EventoRetorno
from dominio.repositorio_eventos import RepositorioEventos
from integracao.processador_assincrono import ENCERRADO, ProcessadorAssincrono
from persistencia.registro_eventos import RegistroEventosCSV
from persistencia.repositorio_eventos_memoria import RepositorioEventosMemoria


def _passado(s=5):
    return datetime.now() - timedelta(seconds=s)


class TestContratoRepositorio(unittest.TestCase):
    """As duas realizações obedecem ao mesmo contrato do domínio."""

    def _realizacoes(self, pasta):
        return [RepositorioEventosMemoria(), RegistroEventosCSV(str(Path(pasta) / "e.csv"))]

    def test_realizacoes_implementam_a_interface_do_dominio(self):
        with tempfile.TemporaryDirectory() as pasta:
            for repositorio in self._realizacoes(pasta):
                self.assertIsInstance(repositorio, RepositorioEventos)

    def test_registrar_e_listar_preservam_ordem_e_tipo(self):
        with tempfile.TemporaryDirectory() as pasta:
            for repositorio in self._realizacoes(pasta):
                repositorio.registrar(EventoRemocao("a", _passado(5)))
                repositorio.registrar(EventoRetorno("a", _passado(2)))
                lidos = repositorio.listar()
                self.assertEqual([type(e) for e in lidos], [EventoRemocao, EventoRetorno])
                self.assertEqual(lidos[0].id_objeto, "a")

    def test_csv_sobrevive_a_reabertura_do_arquivo(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = str(Path(pasta) / "e.csv")
            RegistroEventosCSV(caminho).registrar(EventoRemocao("x", _passado()))
            self.assertEqual(len(RegistroEventosCSV(caminho).listar()), 1)


class _CapturadorFalso:
    def __init__(self, n):
        self._n, self.liberado = n, False

    def proximo_frame(self):
        if self._n == 0:
            return None
        self._n -= 1
        return "frame"

    def liberar(self):
        self.liberado = True


class _DetectorFalso:
    def detectar(self, frame):
        return [], []


def _esperar_fim(processador, limite_s=3):
    inicio = time.time()
    while processador.estado != ENCERRADO and time.time() - inicio < limite_s:
        time.sleep(0.01)


class TestProcessadorAssincrono(unittest.TestCase):

    def test_entrega_resultados_e_libera_a_fonte(self):
        capturador = _CapturadorFalso(3)
        processador = ProcessadorAssincrono(lambda: capturador, _DetectorFalso)
        processador.start()
        _esperar_fim(processador)
        self.assertEqual(processador.estado, ENCERRADO)
        self.assertIsNone(processador.erro)
        self.assertTrue(capturador.liberado)
        self.assertIsNotNone(processador.proximo_resultado())

    def test_falha_de_captura_vira_mensagem_para_o_usuario(self):
        def capturador_com_defeito():
            raise RuntimeError("Não foi possível abrir a fonte de vídeo: 0")
        processador = ProcessadorAssincrono(capturador_com_defeito, _DetectorFalso)
        processador.start()
        _esperar_fim(processador)
        self.assertIn("fonte de vídeo", processador.erro)


if __name__ == "__main__":
    unittest.main()
