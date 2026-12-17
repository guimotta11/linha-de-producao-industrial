[English](README.md) · [Português](README.pt-BR.md) · **Español**

# Procesamiento de piezas en AWS

El laboratorio lleva a AWS el patrón productor–consumidor de la simulación en Python. Cada mensaje representa una pieza en una etapa de producción. El laboratorio procesa cada pieza validando su evento y registrando la etapa.

```mermaid
flowchart LR
    CLI["AWS CLI"] --> SQS["Cola de piezas en SQS"]
    SQS --> Lambda["Validación del evento en Lambda"]
    Lambda --> CW["CloudWatch Logs"]
    SQS --> DLQ["Cola de mensajes fallidos en SQS"]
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

Sustituye `QUEUE_URL`, `FAILED_QUEUE_URL` y `LOG_GROUP_NAME` por los valores de `QueueUrl`, `FailedQueueUrl` y `LogGroupName` devueltos por la pila. Ejecuta los comandos desde `aws-lab`.

```sh
aws sqs send-message --region us-east-1 --queue-url "QUEUE_URL" --message-body file://examples/peca-valida.json
aws sqs send-message --region us-east-1 --queue-url "QUEUE_URL" --message-body file://examples/peca-invalida.json
aws logs tail "LOG_GROUP_NAME" --region us-east-1 --since 10m
```

Busca `peca_processada` en los registros del primer mensaje y `falha_validacao` en los del segundo. Compara el `message_id` del registro con el `MessageId` devuelto por el comando de envío. Si los registros aún no aparecen, espera a que se vuelva a consultar la cola y repite el comando de lectura de registros.

Espera unos minutos a que se realicen los reintentos del mensaje inválido. Luego consulta la cola de mensajes fallidos y revisa el cuerpo del mensaje.

```sh
aws sqs receive-message --region us-east-1 --queue-url "FAILED_QUEUE_URL" --wait-time-seconds 10
```

La métrica `ApproximateNumberOfMessagesVisible` de Amazon SQS en CloudWatch también muestra si se han acumulado mensajes en la cola de mensajes fallidos. [Métricas de Amazon SQS](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-available-cloudwatch-metrics.html)

## Eliminar los recursos

```sh
sam delete --stack-name linha-producao-lab --region us-east-1
```
