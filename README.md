**English** · [Português](README.pt-BR.md) · [Español](README.es.md)

# Industrial Production Line

[![AWS lab validation](https://github.com/guimotta11/linha-de-producao-industrial/actions/workflows/aws-lab.yml/badge.svg?event=pull_request)](https://github.com/guimotta11/linha-de-producao-industrial/actions/workflows/aws-lab.yml)

A producer–consumer simulation of an industrial production line. Locally, Python threads add and remove parts from a bounded queue, and a chart shows how queue occupancy changes over time.

## Run the simulation locally

With Python installed, run these commands from the repository root.

```sh
python -m pip install matplotlib
python estrutura.py
```

## AWS lab

The cloud version uses the same producer–consumer pattern. The AWS CLI sends part events to Amazon SQS, an AWS Lambda function written in Python validates them, and Amazon CloudWatch records the results. The infrastructure is defined with AWS SAM. The lab also shows what happens when a message repeatedly fails validation.

[Lab architecture, deployment, and testing guide](aws-lab/README.md)

<a name="resultados-dos-testes-na-aws"></a>

## AWS test results

On December 17, 2026, the template passed `sam validate --lint`, and the test stack was successfully deployed to `us-east-2`.

- **Valid part `peca-001`** — CloudWatch logged `peca_processada` at the `inspecao` stage.
- **Invalid part `peca-002`** — CloudWatch logged five validation failures. The message reached the SQS dead-letter queue with the same ID returned when it was sent, about five and a half minutes later.

The stack and deployment bucket were removed after testing. [Validation results in PR #1](https://github.com/guimotta11/linha-de-producao-industrial/pull/1)

### CloudWatch alarm and message recovery

On January 1, 2027, I tested the recovery flow in `us-east-2` using the AWS service APIs. The alarm checks the maximum number of visible messages in the SQS dead-letter queue (DLQ) every 60 seconds. One visible message is enough to trigger it.

- **Detection.** After five failed validations, the message for `peca-002` reached the DLQ with its original message ID. I first observed it there at 17:31:09 UTC. CloudWatch entered `ALARM` at 17:34:05 UTC, **2 minutes 56 seconds** later.
- **Recovery.** I changed the stage from `desconhecida` to `inspecao` and sent a new message for the same part. I confirmed `peca_processada` in CloudWatch Logs using the new message ID before deleting the original from the DLQ.
- **Verification.** At 17:37:05 UTC, the alarm returned to `OK`. The DLQ had **zero visible messages and zero messages in flight**.

In a separate deployment, CloudFormation created all seven resources and returned four outputs. Lambda processed `peca-001`, both queues were empty and the alarm stayed in `OK`. I removed the temporary resources and the deployment bucket. [Test results in PR #3](https://github.com/guimotta11/linha-de-producao-industrial/pull/3)
