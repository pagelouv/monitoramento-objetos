"""CT-F3 (parte integração): conversão da saída do YOLO para Deteccao (contrato v1.0)."""
import unittest
from datetime import datetime, timedelta

from integracao.conversor import caixa_para_deteccao


def _agora():
    return datetime.now() - timedelta(seconds=1)


class TestConversor(unittest.TestCase):

    def test_caixa_valida_vira_deteccao_normalizada(self):
        d = caixa_para_deteccao(100, 100, 300, 200, 640, 480, _agora())
        self.assertAlmostEqual(d.centro_x, 200 / 640)
        self.assertAlmostEqual(d.centro_y, 150 / 480)

    def test_caixa_fora_do_quadro_e_descartada_e_registrada(self):
        with self.assertLogs("monitoramento", level="WARNING"):
            self.assertIsNone(caixa_para_deteccao(900, 100, 1100, 200, 640, 480, _agora()))

    def test_dimensoes_de_quadro_invalidas_sao_descartadas(self):
        with self.assertLogs("monitoramento", level="WARNING"):
            self.assertIsNone(caixa_para_deteccao(1, 1, 2, 2, 0, 480, _agora()))

    def test_coordenada_nao_numerica_e_descartada(self):
        with self.assertLogs("monitoramento", level="WARNING"):
            self.assertIsNone(caixa_para_deteccao(float("nan"), 1, 2, 2, 640, 480, _agora()))


if __name__ == "__main__":
    unittest.main()
