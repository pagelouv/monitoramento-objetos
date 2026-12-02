"""
Casos de aceitação (Fase 5, Etapa 29): um caso por critério de aceitação
de prioridade alta do Roteiro de Requisitos, mais entradas inválidas.
O resultado esperado de cada caso está descrito no Plano de Testes.
"""
import unittest
from datetime import datetime, timedelta

from dominio.deteccao import Deteccao
from dominio.estado_presenca import EstadoPresenca
from dominio.evento_remocao import EventoRemocao
from dominio.evento_retorno import EventoRetorno
from dominio.excecoes import DadoInvalidoException
from dominio.gerenciador_objetos import GerenciadorObjetos
from persistencia.repositorio_eventos_memoria import RepositorioEventosMemoria
from validacao.metricas import avaliar_remocoes


def _t0(s=60):
    return datetime.now() - timedelta(seconds=s)


class TestAceitacao(unittest.TestCase):

    def setUp(self):
        self.repo = RepositorioEventosMemoria()
        self.g = GerenciadorObjetos(timedelta(seconds=3), self.repo, 0.12)

    def test_ct001_objeto_presente_e_exibido_como_presente(self):          # CA-01
        self.g.cadastrar("m1", "Mouse", 0.6, 0.7)
        t = _t0()
        self.g.processar_frame([Deteccao(0.62, 0.69, t)], t)
        self.assertEqual(self.g.buscar("m1").estado, EstadoPresenca.PRESENTE)

    def test_ct002_quatro_objetos_presentes_ao_mesmo_tempo(self):          # CA-01 / RF03
        posicoes = [(0.15, 0.2), (0.4, 0.2), (0.65, 0.7), (0.85, 0.8)]
        for i, (x, y) in enumerate(posicoes):
            self.g.cadastrar(f"o{i}", f"Objeto {i}", x, y)
        t = _t0()
        self.g.processar_frame([Deteccao(x, y, t) for x, y in posicoes], t)
        self.assertTrue(all(o.estado == EstadoPresenca.PRESENTE for o in self.g.listar_objetos()))
        self.assertEqual(self.repo.listar(), [])

    def test_ct003_oclusao_dentro_da_tolerancia_nao_gera_remocao(self):    # CA-02
        self.g.cadastrar("m1", "Mouse", 0.6, 0.7)
        t = _t0()
        self.g.processar_frame([Deteccao(0.6, 0.7, t)], t)
        self.g.processar_frame([], t + timedelta(seconds=2))
        self.assertEqual(self.g.buscar("m1").estado, EstadoPresenca.AUSENTE_EM_AVALIACAO)
        self.assertEqual(self.repo.listar(), [])

    def test_ct004_ausencia_acima_da_tolerancia_gera_evento_com_objeto_e_instante(self):  # CA-03
        self.g.cadastrar("m1", "Mouse", 0.6, 0.7)
        t = _t0()
        self.g.processar_frame([Deteccao(0.6, 0.7, t)], t)
        instante = t + timedelta(seconds=5)
        self.g.processar_frame([], instante)
        eventos = self.repo.listar()
        self.assertEqual(len(eventos), 1)
        self.assertIsInstance(eventos[0], EventoRemocao)
        self.assertEqual((eventos[0].id_objeto, eventos[0].instante), ("m1", instante))

    def test_ct005_tolerancia_ajustada_em_execucao_muda_o_resultado(self):  # CA-07
        self.g.cadastrar("m1", "Mouse", 0.6, 0.7)
        t = _t0()
        self.g.processar_frame([Deteccao(0.6, 0.7, t)], t)
        self.g.definir_tolerancia(timedelta(seconds=10))
        self.g.processar_frame([], t + timedelta(seconds=5))
        self.assertEqual(self.repo.listar(), [])
        self.g.definir_tolerancia(timedelta(seconds=1))
        self.g.processar_frame([], t + timedelta(seconds=6))
        self.assertEqual(len(self.repo.listar()), 1)

    def test_ct006_quinto_objeto_e_rejeitado(self):                          # RF03
        for i in range(4):
            self.g.cadastrar(f"o{i}", f"O{i}", 0.1 * i, 0.1)
        with self.assertRaises(DadoInvalidoException):
            self.g.cadastrar("o4", "O4", 0.9, 0.9)
        self.assertEqual(len(self.g.listar_objetos()), 4)

    def test_ct007_retorno_do_objeto_gera_evento_de_retorno(self):          # Definição 2.2
        self.g.cadastrar("m1", "Mouse", 0.6, 0.7)
        t = _t0()
        self.g.processar_frame([Deteccao(0.6, 0.7, t)], t)
        self.g.processar_frame([], t + timedelta(seconds=5))
        volta = t + timedelta(seconds=8)
        self.g.processar_frame([Deteccao(0.6, 0.7, volta)], volta)
        self.assertEqual([type(e) for e in self.repo.listar()], [EventoRemocao, EventoRetorno])

    def test_ct008_metrica_de_falsos_alertas_aplica_o_limite_de_5_por_cento(self):  # CA-04 (ferramental)
        ok = avaliar_remocoes([("a", 3.0)], [], total_oclusoes=20)
        ruim = avaliar_remocoes([("a", 3.0), ("b", 9.0)], [], total_oclusoes=20)
        self.assertLessEqual(ok["taxa_falsos_alertas"], 0.05)
        self.assertGreater(ruim["taxa_falsos_alertas"], 0.05)

    # entradas inválidas
    def test_ct011_tolerancia_zero_ou_negativa_e_rejeitada(self):
        self.g.cadastrar("m1", "Mouse", 0.6, 0.7)
        for segundos in (0, -3):
            with self.assertRaises(DadoInvalidoException):
                self.g.definir_tolerancia(timedelta(seconds=segundos))

    def test_ct012_id_duplicado_ou_vazio_e_rejeitado(self):
        self.g.cadastrar("m1", "Mouse", 0.6, 0.7)
        with self.assertRaises(DadoInvalidoException):
            self.g.cadastrar("m1", "Outro", 0.1, 0.1)
        with self.assertRaises(DadoInvalidoException):
            self.g.cadastrar("  ", "Sem id", 0.1, 0.1)

    def test_ct013_deteccao_com_instante_futuro_e_rejeitada(self):
        with self.assertRaises(DadoInvalidoException):
            Deteccao(0.5, 0.5, datetime.now() + timedelta(hours=1))


if __name__ == "__main__":
    unittest.main()
