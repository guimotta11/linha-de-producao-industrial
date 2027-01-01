import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from src.processador import lambda_handler

EXEMPLOS = Path(__file__).resolve().parents[1] / "examples"


class TestProcessador(unittest.TestCase):
    def executar(self, registros):
        saida = io.StringIO()
        with redirect_stdout(saida):
            resultado = lambda_handler({"Records": registros}, None)
        logs = [json.loads(linha) for linha in saida.getvalue().splitlines()]
        return resultado, logs

    def test_lote_misto_retorna_apenas_a_mensagem_invalida_para_nova_tentativa(self):
        registros = [
            {"messageId": "ruim", "body": (EXEMPLOS / "peca-invalida.json").read_text()},
            {"messageId": "boa", "body": (EXEMPLOS / "peca-valida.json").read_text()},
        ]

        resultado, logs = self.executar(registros)

        self.assertEqual(resultado, {"batchItemFailures": [{"itemIdentifier": "ruim"}]})
        self.assertEqual(logs[0]["status"], "falha_validacao")
        self.assertEqual(logs[0]["message_id"], "ruim")
        self.assertEqual(logs[1], {
            "status": "peca_processada",
            "message_id": "boa",
            "peca_id": "peca-001",
            "etapa": "inspecao",
        })

    def test_peca_corrigida_preserva_id_e_e_processada(self):
        original = json.loads((EXEMPLOS / "peca-invalida.json").read_text())
        body = (EXEMPLOS / "peca-corrigida.json").read_text()
        resultado, logs = self.executar([{"messageId": "corrigida", "body": body}])

        self.assertEqual(resultado, {"batchItemFailures": []})
        self.assertEqual(logs[0]["status"], "peca_processada")
        self.assertEqual(logs[0]["peca_id"], original["peca_id"])
        self.assertEqual(logs[0]["etapa"], "inspecao")

    def test_corpos_invalidos_nao_interrompem_o_lote(self):
        for body in ("{nao-json", "[]", '{"etapa":"montagem"}', '{"peca_id":"p-1","etapa":[]}'):
            with self.subTest(body=body):
                resultado, logs = self.executar([{"messageId": "ruim", "body": body}])
                self.assertEqual(resultado["batchItemFailures"], [{"itemIdentifier": "ruim"}])
                self.assertEqual(logs[0]["status"], "falha_validacao")
                self.assertNotIn("body", logs[0])


if __name__ == "__main__":
    unittest.main()
