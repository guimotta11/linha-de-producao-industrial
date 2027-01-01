[English](README.md) · [Português](README.pt-BR.md) · **Español**

# Procesamiento de piezas en AWS

El laboratorio lleva a AWS el patrón productor–consumidor de la simulación en Python. Cada mensaje representa una pieza en una etapa de producción. El laboratorio procesa cada pieza validando su evento y registrando la etapa.

```mermaid
flowchart LR
    CLI["AWS CLI"] --> SQS["Cola de piezas en SQS"]
    SQS --> Lambda["Validación del evento en Lambda"]
    Lambda --> CW["CloudWatch Logs"]
    SQS --> DLQ["Cola de mensajes fallidos en SQS"]
    DLQ --> Alarm["Alarma de CloudWatch"]
```

La función informa de los errores de cada mensaje. Así, Lambda puede confirmar los elementos válidos del lote y reintentar solo los que fallaron. Tras cinco recepciones sin éxito, SQS envía el mensaje a la cola de mensajes fallidos. Una cola estándar puede entregar mensajes duplicados. Como el laboratorio solo escribe registros, una entrega duplicada puede generar una línea adicional. Una versión que almacene resultados debe usar una clave de idempotencia por evento. [Uso de Lambda con Amazon SQS](https://docs.aws.amazon.com/lambda/latest/dg/with-sqs.html)

La plantilla de AWS SAM crea las dos colas con cifrado administrado por SQS y un grupo de registros con siete días de retención. La función puede leer y consumir mensajes de la cola principal y escribir en su grupo de registros.

## Ejecutar las pruebas localmente

Ejecuta este comando con Python 3.12 desde la carpeta `aws-lab`. Las pruebas del procesador usan únicamente la biblioteca estándar de Python.

```sh
python -m unittest discover -s tests -v
```

## Desplegar

Usa AWS CLI v2 y AWS SAM CLI con credenciales configuradas para una cuenta de laboratorio. La identidad que realiza el despliegue necesita permiso para crear los recursos de la plantilla, incluido el rol de IAM de la función. Los comandos usan `us-east-1` como ejemplo. Si usas otra región, ajusta todos los comandos. Los recursos desplegados pueden generar costos. [Despliegue con AWS SAM](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/using-sam-cli-deploy.html)

Desde `aws-lab`, valida la plantilla y ejecuta el despliegue guiado.

```sh
sam validate --lint --region us-east-1
sam deploy --guided --stack-name linha-producao-lab --region us-east-1 --capabilities CAPABILITY_IAM
aws cloudformation describe-stacks --stack-name linha-producao-lab --region us-east-1 --query "Stacks[0].Outputs" --output table
```

`CAPABILITY_IAM` indica que aceptas que CloudFormation cree el rol de ejecución. El despliegue puede empaquetar la función directamente porque el código usa únicamente la biblioteca estándar de Python.

## Probar el flujo de mensajes

Usa un laboratorio dedicado con las colas vacías. Sustituye `ALARM_NAME` por el valor de `FailedQueueAlarmName` devuelto por la pila. Confirma que la alarma esté en `OK` antes de enviar los ejemplos. Una alarma nueva puede empezar en `INSUFFICIENT_DATA`.

```sh
aws cloudwatch describe-alarms --region us-east-1 --alarm-names "ALARM_NAME" --query "MetricAlarms[0].StateValue" --output text
```

Sustituye `QUEUE_URL`, `FAILED_QUEUE_URL` y `LOG_GROUP_NAME` por los valores de `QueueUrl`, `FailedQueueUrl` y `LogGroupName` devueltos por la pila. Ejecuta los comandos desde `aws-lab`.

```sh
aws sqs send-message --region us-east-1 --queue-url "QUEUE_URL" --message-body file://examples/peca-valida.json
aws sqs send-message --region us-east-1 --queue-url "QUEUE_URL" --message-body file://examples/peca-invalida.json
aws logs tail "LOG_GROUP_NAME" --region us-east-1 --since 10m
```

Busca `peca_processada` en los registros del primer mensaje y `falha_validacao` en los del segundo. Compara el `message_id` del registro con el `MessageId` devuelto por el comando de envío. Si los registros aún no aparecen, espera a que se vuelva a consultar la cola y repite el comando de lectura de registros.

## Supervisar la cola de mensajes fallidos y recuperar una pieza

Tras cinco recepciones sin éxito, SQS mueve el mensaje inválido a la cola de mensajes fallidos (DLQ). CloudWatch evalúa el máximo de `ApproximateNumberOfMessagesVisible` de esa cola cada 60 segundos. Un valor de al menos 1 activa el estado `ALARM`. La ausencia de datos no cuenta como incumplimiento. Consulta el historial y espera a que aparezca `ALARM` antes de recibir el mensaje. Las métricas pueden tardar varios minutos en aparecer. [Alarma de la DLQ en CloudWatch](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/dead-letter-queues-alarms-cloudwatch.html)

```sh
aws cloudwatch describe-alarm-history --region us-east-1 --alarm-name "ALARM_NAME" --history-item-type StateUpdate --query "AlarmHistoryItems[].[Timestamp,HistorySummary]" --output table
aws cloudwatch describe-alarms --region us-east-1 --alarm-names "ALARM_NAME" --query "MetricAlarms[0].StateValue" --output text
```

Al recibir el mensaje, este queda invisible durante cinco minutos. Esto por sí solo puede devolver la alarma a `OK`. Confirma que `MessageId` coincida con el envío original y que el cuerpo sea el del ejemplo inválido. Guarda el `ReceiptHandle` actual como `RECEIPT_HANDLE`. Usa el ID original en lugar de `ORIGINAL_ID` para localizar el error de validación.

```sh
aws sqs receive-message --region us-east-1 --queue-url "FAILED_QUEUE_URL" --wait-time-seconds 10 --visibility-timeout 300 --max-number-of-messages 1
aws logs filter-log-events --region us-east-1 --log-group-name "LOG_GROUP_NAME" --filter-pattern '"ORIGINAL_ID"' --query "events[].message"
```

La etapa `desconhecida` es inválida. El ejemplo corregido conserva `peca-002` y usa `inspecao`. Envíalo una sola vez a la cola principal. Sustituye `CORRECTED_ID` por el **nuevo** `MessageId` y confirma en los registros el evento `peca_processada` de `peca-002` en la etapa `inspecao`. Si el registro tarda en aparecer, repite solo la consulta.

```sh
aws sqs send-message --region us-east-1 --queue-url "QUEUE_URL" --message-body file://examples/peca-corrigida.json
aws logs filter-log-events --region us-east-1 --log-group-name "LOG_GROUP_NAME" --filter-pattern '"CORRECTED_ID"' --query "events[].message"
```

Solo después de confirmar el éxito, elimina el mensaje original de la DLQ con el identificador de recepción actual. Si el plazo de visibilidad ha caducado, vuelve a recibir el mensaje y verifica el ID antes de usar el nuevo identificador. Si tienes dudas sobre el procesamiento, conserva el original e investiga antes de reenviar.

```sh
aws sqs delete-message --region us-east-1 --queue-url "FAILED_QUEUE_URL" --receipt-handle "RECEIPT_HANDLE"
aws sqs get-queue-attributes --region us-east-1 --queue-url "FAILED_QUEUE_URL" --attribute-names ApproximateNumberOfMessages ApproximateNumberOfMessagesNotVisible
aws cloudwatch describe-alarms --region us-east-1 --alarm-names "ALARM_NAME" --query "MetricAlarms[0].StateValue" --output text
```

Comprueba que ambos contadores de la DLQ estén a cero y que la alarma vuelva a `OK`. Una cola estándar puede entregar duplicados. Si falla el procesador, corrígelo antes de considerar el redrive. El redrive de SQS no permite modificar un cuerpo inválido. [Redrive de SQS](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-configure-dead-letter-queue-redrive.html)

## Eliminar los recursos

```sh
sam delete --stack-name linha-producao-lab --region us-east-1
```
