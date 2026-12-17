[English](README.md) · **Português** · [Español](README.es.md)

# Processamento de peças na AWS

O laboratório leva o padrão produtor–consumidor da simulação em Python para a AWS. Cada mensagem representa uma peça em uma etapa de produção. Processar uma peça, neste laboratório, significa validar o evento e registrar a etapa.

```mermaid
flowchart LR
    CLI["AWS CLI"] --> SQS["SQS: fila de peças"]
    SQS --> Lambda["Lambda: validação do evento"]
    Lambda --> CW["CloudWatch Logs"]
    SQS --> DLQ["SQS: fila de mensagens com falha"]
```

A função informa as falhas por mensagem, então o Lambda pode confirmar os itens válidos de um lote e deixar os demais para nova tentativa. Após cinco recebimentos sem sucesso, o SQS encaminha a mensagem à fila de falhas. A fila padrão pode entregar duplicatas. Como o laboratório apenas emite logs, uma entrega duplicada pode gerar uma linha extra. Uma versão que grave resultados deve usar uma chave de idempotência por evento. [SQS como origem de eventos do Lambda](https://docs.aws.amazon.com/lambda/latest/dg/with-sqs.html)

O template do AWS SAM cria as duas filas com criptografia gerenciada pelo SQS e um grupo de logs com retenção de sete dias. A função tem acesso de leitura e consumo à fila principal e de escrita a seu grupo de logs.

## Verificar localmente

A partir da pasta `aws-lab`, execute com Python 3.12. Os testes do processador usam apenas a biblioteca padrão.

```sh
python -m unittest discover -s tests -v
```

## Implantar

Use AWS CLI v2 e AWS SAM CLI com credenciais configuradas para uma conta de laboratório. A identidade de implantação precisa poder criar os recursos do template, incluindo o papel IAM da função. Os comandos usam `us-east-1` como exemplo. Se usar outra região, ajuste todos os comandos. Os recursos implantados podem gerar cobranças. [Documentação de implantação com AWS SAM](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/using-sam-cli-deploy.html)

Na pasta `aws-lab`, valide o template e faça a implantação guiada.

```sh
sam validate --lint --region us-east-1
sam deploy --guided --stack-name linha-producao-lab --region us-east-1 --capabilities CAPABILITY_IAM
aws cloudformation describe-stacks --stack-name linha-producao-lab --region us-east-1 --query "Stacks[0].Outputs" --output table
```

`CAPABILITY_IAM` reconhece a criação do papel de execução pelo CloudFormation. A implantação não precisa de uma etapa separada de build porque o código usa apenas módulos da biblioteca padrão do Python.

## Demonstrar o fluxo

Substitua `QUEUE_URL`, `FAILED_QUEUE_URL` e `LOG_GROUP_NAME` pelos valores de `QueueUrl`, `FailedQueueUrl` e `LogGroupName` retornados pela stack. Execute da pasta `aws-lab`.

```sh
aws sqs send-message --region us-east-1 --queue-url "QUEUE_URL" --message-body file://examples/peca-valida.json
aws sqs send-message --region us-east-1 --queue-url "QUEUE_URL" --message-body file://examples/peca-invalida.json
aws logs tail "LOG_GROUP_NAME" --region us-east-1 --since 10m
```

Procure nos logs por `peca_processada` para a primeira mensagem e `falha_validacao` para a segunda. Compare o `message_id` do log com o `MessageId` retornado pelo comando de envio. Se os logs ainda não aparecerem, aguarde uma nova leitura da fila e repita o comando.

Aguarde alguns minutos para as novas tentativas da mensagem inválida. Depois, consulte a fila de falhas e confira o corpo da mensagem.

```sh
aws sqs receive-message --region us-east-1 --queue-url "FAILED_QUEUE_URL" --wait-time-seconds 10
```

Na métrica `ApproximateNumberOfMessagesVisible` do Amazon SQS no CloudWatch, também é possível acompanhar se a fila de falhas acumulou mensagens. [Métricas do Amazon SQS](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-available-cloudwatch-metrics.html)

## Remover os recursos

```sh
sam delete --stack-name linha-producao-lab --region us-east-1
```
