[English](README.md) · [Português](README.pt-BR.md) · **Español**

# Línea de producción industrial

[![Validación del laboratorio de AWS](https://github.com/guimotta11/linha-de-producao-industrial/actions/workflows/aws-lab.yml/badge.svg?event=pull_request)](https://github.com/guimotta11/linha-de-producao-industrial/actions/workflows/aws-lab.yml)

Simulación de una línea de producción industrial con productores y consumidores. En la versión local, hilos de Python agregan y retiran piezas de una cola de capacidad limitada. El gráfico muestra cómo cambia la ocupación de la cola con el tiempo.

## Ejecutar la simulación local

Con Python instalado, ejecuta estos comandos desde la raíz del repositorio.

```sh
python -m pip install matplotlib
python estrutura.py
```

## Laboratorio en AWS

La versión en la nube usa el mismo patrón de productores y consumidores. La AWS CLI envía eventos de piezas a Amazon SQS, una función de AWS Lambda escrita en Python los valida y Amazon CloudWatch registra los resultados. La infraestructura está definida con AWS SAM. El laboratorio también muestra qué sucede cuando un mensaje falla repetidamente en la validación.

[Guía de arquitectura, despliegue y pruebas del laboratorio](aws-lab/README.es.md)

## Resultados de las pruebas en AWS

El 17 de diciembre de 2026, la plantilla pasó la validación con `sam validate --lint` y la pila de prueba se desplegó correctamente en `us-east-2`.

- **Pieza válida `peca-001`** — CloudWatch registró `peca_processada` en la etapa `inspecao`.
- **Pieza inválida `peca-002`** — CloudWatch registró cinco errores de validación. El mensaje llegó a la cola de mensajes fallidos de SQS con el mismo ID devuelto en el envío, aproximadamente cinco minutos y medio después.

La pila y el bucket de despliegue se eliminaron tras la prueba. [Resultados de la validación en el PR #1](https://github.com/guimotta11/linha-de-producao-industrial/pull/1)

### Alarma de CloudWatch y recuperación del mensaje

El 1 de enero de 2027 probé la recuperación en `us-east-2` mediante las API de AWS. Cada 60 segundos, la alarma evalúa el número máximo de mensajes visibles en la cola de mensajes fallidos de SQS (DLQ). Basta un mensaje visible para activarla.

- **Detección.** Tras cinco errores de validación, el mensaje de la pieza `peca-002` llegó a la DLQ con su ID original. Lo observé por primera vez en la cola a las 17:31:09 UTC. CloudWatch pasó al estado `ALARM` a las 17:34:05 UTC, **2 minutos y 56 segundos** después.
- **Recuperación.** Cambié la etapa de `desconhecida` a `inspecao` y envié un nuevo mensaje para la misma pieza. Confirmé el registro `peca_processada` en CloudWatch Logs mediante el nuevo ID del mensaje antes de eliminar el original de la DLQ.
- **Verificación.** A las 17:37:05 UTC, la alarma volvió a `OK`. La DLQ tenía **cero mensajes visibles y cero en proceso**.

En otro despliegue, CloudFormation creó los siete recursos y devolvió cuatro valores de salida. Lambda procesó `peca-001`, ambas colas quedaron vacías y la alarma permaneció en `OK`. Eliminé los recursos temporales y el bucket de despliegue. [Resultados de las pruebas en el PR #3](https://github.com/guimotta11/linha-de-producao-industrial/pull/3)
