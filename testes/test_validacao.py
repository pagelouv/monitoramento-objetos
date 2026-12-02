import unittest

from validacao.metricas import avaliar_remocoes, fps_medio


class TestMetricas(unittest.TestCase):

    def test_sem_falsos_alertas_atende_ca04(self):
        r = avaliar_remocoes([("a", 10.0)], [("a", 10.5)], total_oclusoes=20)
        self.assertEqual(r["verdadeiros"], 1)
        self.assertEqual(r["falsos_alertas"], 0)
        self.assertEqual(r["taxa_falsos_alertas"], 0.0)

    def test_um_falso_alerta_em_vinte_oclusoes_e_cinco_por_cento(self):
        r = avaliar_remocoes([("a", 3.0)], [], total_oclusoes=20)
        self.assertEqual(r["falsos_alertas"], 1)
        self.assertAlmostEqual(r["taxa_falsos_alertas"], 0.05)

    def test_remocao_real_nao_detectada_e_contada_como_perdida(self):
        r = avaliar_remocoes([], [("a", 10.0)], total_oclusoes=20)
        self.assertEqual(r["remocoes_perdidas"], 1)

    def test_fps(self):
        self.assertEqual(fps_medio(100, 10), 10.0)
        self.assertEqual(fps_medio(100, 0), 0.0)


if __name__ == "__main__":
    unittest.main()
