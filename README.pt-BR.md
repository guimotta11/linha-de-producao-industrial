[English](README.md) · **Português** · [Español](README.es.md)

# Linha de produção industrial

[![Validação do laboratório AWS](https://github.com/guimotta11/linha-de-producao-industrial/actions/workflows/aws-lab.yml/badge.svg?event=pull_request)](https://github.com/guimotta11/linha-de-producao-industrial/actions/workflows/aws-lab.yml)

Simulação de uma linha de produção com produtores e consumidores. Na versão local, threads Python colocam e retiram peças de uma fila com capacidade limitada. O gráfico mostra como a ocupação da fila muda durante a execução.

## Simulação local

Com Python instalado, execute na raiz do repositório.

```sh
python -m pip install matplotlib
python estrutura.py
```

## Laboratório na AWS

A versão em nuvem usa o mesmo fluxo de produção e consumo. A AWS CLI envia eventos de peças para o Amazon SQS, uma função AWS Lambda em Python consome os eventos e o Amazon CloudWatch registra o resultado. O laboratório também mostra o que acontece quando uma mensagem falha várias vezes.

[Arquitetura, implantação e testes do laboratório](aws-lab/README.pt-BR.md)

## Resultados dos testes na AWS

Em 17 de dezembro de 2026, o template passou no `sam validate --lint` e a stack de teste foi implantada com sucesso em `us-east-2`.

- **Peça válida `peca-001`** — o CloudWatch registrou `peca_processada` na etapa `inspecao`.
- **Peça inválida `peca-002`** — o CloudWatch registrou cinco falhas de validação. A mensagem chegou à fila de falhas do SQS com o mesmo ID retornado no envio, cerca de cinco minutos e meio depois.

A stack e o bucket de implantação foram removidos após o teste. [PR #1 com os resultados da validação](https://github.com/guimotta11/linha-de-producao-industrial/pull/1)
