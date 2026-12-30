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
