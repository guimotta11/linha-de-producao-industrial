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

### Alarme do CloudWatch e recuperação da mensagem

Em 1º de janeiro de 2027, testei a recuperação em `us-east-2` pelas APIs da AWS. A cada 60 segundos, o alarme avalia o número máximo de mensagens visíveis na fila de falhas do SQS (DLQ). Uma mensagem visível já é suficiente para acioná-lo.

- **Detecção.** Após cinco falhas de validação, a mensagem da peça `peca-002` chegou à DLQ com o ID original. Observei a mensagem na fila pela primeira vez às 17:31:09 UTC. O CloudWatch entrou em `ALARM` às 17:34:05 UTC, **2 minutos e 56 segundos** depois.
- **Recuperação.** Corrigi a etapa de `desconhecida` para `inspecao` e enviei uma nova mensagem para a mesma peça. Confirmei o registro `peca_processada` no CloudWatch Logs pelo novo ID da mensagem antes de excluir a original da DLQ.
- **Verificação.** Às 17:37:05 UTC, o alarme voltou a `OK`. A DLQ tinha **zero mensagens visíveis e zero em processamento**.

Em outra implantação, o CloudFormation criou os sete recursos e retornou quatro saídas. A Lambda processou `peca-001`, as duas filas ficaram vazias e o alarme permaneceu em `OK`. Removi os recursos temporários e o bucket de implantação. [Resultados dos testes no PR #3](https://github.com/guimotta11/linha-de-producao-industrial/pull/3)
