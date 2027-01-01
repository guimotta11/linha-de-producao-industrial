[English](README.md) · **Português** · [Español](README.es.md)

# Processamento de peças na AWS

O laboratório leva o padrão produtor–consumidor da simulação em Python para a AWS. Cada mensagem representa uma peça em uma etapa de produção. Processar uma peça, neste laboratório, significa validar o evento e registrar a etapa.

```mermaid
flowchart LR
    CLI["AWS CLI"] --> SQS["SQS: fila de peças"]
    SQS --> Lambda["Lambda: validação do evento"]
    Lambda --> CW["CloudWatch Logs"]
    SQS --> DLQ["SQS: fila de mensagens com falha"]
    DLQ --> Alarm["Alarme do CloudWatch"]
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

Use um laboratório dedicado com as filas vazias. Substitua `ALARM_NAME` pelo valor de `FailedQueueAlarmName` retornado pela stack. Confirme que o alarme está em `OK` antes de enviar os exemplos. Um alarme novo pode começar em `INSUFFICIENT_DATA`.

```sh
aws cloudwatch describe-alarms --region us-east-1 --alarm-names "ALARM_NAME" --query "MetricAlarms[0].StateValue" --output text
```

Substitua `QUEUE_URL`, `FAILED_QUEUE_URL` e `LOG_GROUP_NAME` pelos valores de `QueueUrl`, `FailedQueueUrl` e `LogGroupName` retornados pela stack. Execute da pasta `aws-lab`.

```sh
aws sqs send-message --region us-east-1 --queue-url "QUEUE_URL" --message-body file://examples/peca-valida.json
aws sqs send-message --region us-east-1 --queue-url "QUEUE_URL" --message-body file://examples/peca-invalida.json
aws logs tail "LOG_GROUP_NAME" --region us-east-1 --since 10m
```

Procure nos logs por `peca_processada` para a primeira mensagem e `falha_validacao` para a segunda. Compare o `message_id` do log com o `MessageId` retornado pelo comando de envio. Se os logs ainda não aparecerem, aguarde uma nova leitura da fila e repita o comando.

## Monitorar a fila de falhas e recuperar uma peça

Após cinco recebimentos sem sucesso, o SQS move a mensagem inválida para a fila de falhas (DLQ). O CloudWatch avalia o máximo de `ApproximateNumberOfMessagesVisible` dessa fila a cada 60 segundos. Um valor de pelo menos 1 aciona o estado `ALARM`. A ausência de dados não conta como violação. Consulte o histórico e aguarde `ALARM` antes de receber a mensagem. As métricas podem levar alguns minutos para aparecer. [Alarme da DLQ no CloudWatch](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/dead-letter-queues-alarms-cloudwatch.html)

```sh
aws cloudwatch describe-alarm-history --region us-east-1 --alarm-name "ALARM_NAME" --history-item-type StateUpdate --query "AlarmHistoryItems[].[Timestamp,HistorySummary]" --output table
aws cloudwatch describe-alarms --region us-east-1 --alarm-names "ALARM_NAME" --query "MetricAlarms[0].StateValue" --output text
```

Ao receber a mensagem, ela fica invisível por cinco minutos. Só isso já pode fazer o alarme voltar a `OK`. Confirme que o `MessageId` corresponde ao envio original e que o corpo é o do exemplo inválido. Guarde o `ReceiptHandle` atual como `RECEIPT_HANDLE`. Use o ID original no lugar de `ORIGINAL_ID` para localizar a falha de validação.

```sh
aws sqs receive-message --region us-east-1 --queue-url "FAILED_QUEUE_URL" --wait-time-seconds 10 --visibility-timeout 300 --max-number-of-messages 1
aws logs filter-log-events --region us-east-1 --log-group-name "LOG_GROUP_NAME" --filter-pattern '"ORIGINAL_ID"' --query "events[].message"
```

A etapa `desconhecida` é inválida. O exemplo corrigido mantém `peca-002` e usa `inspecao`. Envie-o uma vez à fila principal. Substitua `CORRECTED_ID` pelo **novo** `MessageId` e confirme nos logs o evento `peca_processada` para `peca-002` na etapa `inspecao`. Se o registro demorar, repita apenas a consulta aos logs.

```sh
aws sqs send-message --region us-east-1 --queue-url "QUEUE_URL" --message-body file://examples/peca-corrigida.json
aws logs filter-log-events --region us-east-1 --log-group-name "LOG_GROUP_NAME" --filter-pattern '"CORRECTED_ID"' --query "events[].message"
```

Só após confirmar o sucesso, exclua a mensagem original da DLQ usando o identificador de recebimento atual. Se o prazo de visibilidade expirou, receba a mensagem novamente e confira o ID antes de usar o novo identificador. Se houver dúvida sobre o processamento, mantenha a original e investigue antes de reenviar.

```sh
aws sqs delete-message --region us-east-1 --queue-url "FAILED_QUEUE_URL" --receipt-handle "RECEIPT_HANDLE"
aws sqs get-queue-attributes --region us-east-1 --queue-url "FAILED_QUEUE_URL" --attribute-names ApproximateNumberOfMessages ApproximateNumberOfMessagesNotVisible
aws cloudwatch describe-alarms --region us-east-1 --alarm-names "ALARM_NAME" --query "MetricAlarms[0].StateValue" --output text
```

Confira se os dois contadores da DLQ estão em zero e se o alarme voltou a `OK`. Uma fila padrão pode entregar duplicatas. Se a falha estiver no processador, corrija-o antes de considerar o redrive. O redrive do SQS não permite editar um corpo inválido. [Redrive do SQS](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-configure-dead-letter-queue-redrive.html)

## Remover os recursos

```sh
sam delete --stack-name linha-producao-lab --region us-east-1
```
