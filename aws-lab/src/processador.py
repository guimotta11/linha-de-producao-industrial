"""Valida eventos de peças e registra o resultado do processamento."""

import json
import re

ETAPAS = ("montagem", "inspecao", "embalagem")
ID_PECA = re.compile(r"[a-zA-Z0-9_-]{1,64}")


def ler_peca(body):
    evento = json.loads(body)
    if not isinstance(evento, dict):
        raise ValueError("O corpo deve ser um objeto JSON")

    peca_id = evento.get("peca_id")
    if not isinstance(peca_id, str) or not ID_PECA.fullmatch(peca_id):
        raise ValueError("peca_id deve ter de 1 a 64 caracteres alfanuméricos, hífens ou underscores")

    etapa = evento.get("etapa")
    if etapa not in ETAPAS:
        raise ValueError("etapa deve ser montagem, inspecao ou embalagem")

    return peca_id, etapa


def lambda_handler(event, _context):
    falhas = []
    for registro in event["Records"]:
        message_id = registro["messageId"]
        try:
            peca_id, etapa = ler_peca(registro["body"])
        except ValueError as erro:
            motivo = "JSON inválido" if isinstance(erro, json.JSONDecodeError) else str(erro)
            print(json.dumps({
                "status": "falha_validacao",
                "message_id": message_id,
                "motivo": motivo,
            }))
            falhas.append({"itemIdentifier": message_id})
        else:
            print(json.dumps({
                "status": "peca_processada",
                "message_id": message_id,
                "peca_id": peca_id,
                "etapa": etapa,
            }))

    return {"batchItemFailures": falhas}
