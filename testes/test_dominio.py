"""
Testes do domínio (Etapa 18): sem câmera, YOLO, arquivo, banco ou tela.
Rodar:  python -m unittest discover -s testes -v
"""
import unittest
from datetime import datetime, timedelta

from dominio.deteccao import Deteccao
from dominio.estado_presenca import EstadoPresenca
from dominio.evento_remocao import EventoRemocao
from dominio.evento_retorno import EventoRetorno
from dominio.excecoes import DadoInvalidoException
from dominio.gerenciador_objetos import GerenciadorObjetos
from dominio.objeto_monitorado import ObjetoMonitorado
from persistencia.repositorio_eventos_memoria import RepositorioEventosMemoria


def _passado(segundos=10):
    return datetime.now() - timedelta(seconds=segundos)


class TestObjetoMonitorado(unittest.TestCase):

    def _objeto(self, tolerancia=3):
        return ObjetoMonitorado("m1", "Mouse", 0.6, 0.7, timedelta(seconds=tolerancia))

    def test_ausencia_alem_da_tolerancia_gera_evento_de_remocao(self):  # CA-03
        objeto, t0 = self._objeto(), _passado()
        objeto.registrar_presenca(t0)
        evento = objeto.registrar_ausencia(t0 + timedelta(seconds=5))
        self.assertIsInstance(evento, EventoRemocao)
        self.assertEqual(evento.id_objeto, "m1")
        self.assertEqual(objeto.estado, EstadoPresenca.REMOVIDO)

    def test_ausencia_dentro_da_tolerancia_nao_gera_remocao(self):  # CA-02
        objeto, t0 = self._objeto(), _passado()
        objeto.registrar_presenca(t0)
        self.assertIsNone(objeto.registrar_ausencia(t0 + timedelta(seconds=1)))
        self.assertEqual(objeto.estado, EstadoPresenca.AUSENTE_EM_AVALIACAO)

    def test_remocao_so_e_confirmada_uma_vez(self):
        objeto, t0 = self._objeto(1), _passado()
        objeto.registrar_presenca(t0)
        self.assertIsNotNone(objeto.registrar_ausencia(t0 + timedelta(seconds=5)))
        self.assertIsNone(objeto.registrar_ausencia(t0 + timedelta(seconds=6)))

    def test_presenca_apos_remocao_gera_evento_de_retorno(self):
        objeto, t0 = self._objeto(1), _passado()
        objeto.registrar_presenca(t0)
        objeto.registrar_ausencia(t0 + timedelta(seconds=5))
        retorno = objeto.registrar_presenca(t0 + timedelta(seconds=7))
        self.assertIsInstance(retorno, EventoRetorno)
        self.assertEqual(objeto.estado, EstadoPresenca.PRESENTE)

    def test_tolerancia_pode_ser_ajustada_em_execucao(self):  # CA-07
        objeto, t0 = self._objeto(1), _passado()
        objeto.registrar_presenca(t0)
        objeto.definir_tolerancia(timedelta(seconds=10))
        self.assertIsNone(objeto.registrar_ausencia(t0 + timedelta(seconds=5)))

    def test_dados_invalidos_sao_rejeitados(self):
        with self.assertRaises(DadoInvalidoException):
            ObjetoMonitorado("m1", "Mouse", 0.6, 0.7, timedelta(seconds=0))
        with self.assertRaises(DadoInvalidoException):
            ObjetoMonitorado("", "Mouse", 0.6, 0.7, timedelta(seconds=3))
        with self.assertRaises(DadoInvalidoException):
            EventoRemocao("m1", datetime.now() + timedelta(days=1))


class TestGerenciadorObjetos(unittest.TestCase):

    def setUp(self):
        self.repositorio = RepositorioEventosMemoria()
        self.gerenciador = GerenciadorObjetos(
            timedelta(seconds=3), repositorio_eventos=self.repositorio,
            limiar_distancia=0.1)

    def test_limite_de_quatro_objetos(self):  # RF03
        for i in range(4):
            self.gerenciador.cadastrar(f"o{i}", f"Objeto {i}", 0.1 * i, 0.1 * i)
        with self.assertRaises(DadoInvalidoException):
            self.gerenciador.cadastrar("o5", "Quinto", 0.9, 0.9)

    def test_id_repetido_e_rejeitado(self):
        self.gerenciador.cadastrar("o1", "A", 0.1, 0.1)
        with self.assertRaises(DadoInvalidoException):
            self.gerenciador.cadastrar("o1", "B", 0.2, 0.2)

    def test_remocao_e_retorno_chegam_ao_repositorio_na_ordem(self):  # RF06
        self.gerenciador.cadastrar("mouse", "Mouse", 0.6, 0.7)
        t0 = _passado(20)
        self.gerenciador.processar_frame([Deteccao(0.6, 0.7, t0)], t0)
        for i in range(1, 6):
            self.gerenciador.processar_frame([], t0 + timedelta(seconds=i))
        t_volta = t0 + timedelta(seconds=7)
        self.gerenciador.processar_frame([Deteccao(0.6, 0.7, t_volta)], t_volta)

        tipos = [type(e) for e in self.repositorio.listar()]
        self.assertEqual(tipos, [EventoRemocao, EventoRetorno])

    def test_deteccao_fora_do_limiar_nao_associa(self):
        self.gerenciador.cadastrar("mouse", "Mouse", 0.1, 0.1)
        t0 = _passado(1)
        self.gerenciador.processar_frame([Deteccao(0.9, 0.9, t0)], t0)
        self.assertNotEqual(self.gerenciador.buscar("mouse").estado, EstadoPresenca.PRESENTE)

    def test_ajuste_de_tolerancia_vale_para_todos_os_objetos(self):  # CA-07
        self.gerenciador.cadastrar("a", "A", 0.2, 0.2)
        self.gerenciador.definir_tolerancia(timedelta(seconds=9))
        t0 = _passado(30)
        self.gerenciador.processar_frame([Deteccao(0.2, 0.2, t0)], t0)
        self.gerenciador.processar_frame([], t0 + timedelta(seconds=5))
        self.assertEqual(self.repositorio.listar(), [])


if __name__ == "__main__":
    unittest.main()
