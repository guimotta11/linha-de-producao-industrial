**English** · [Português](README.pt-BR.md) · [Español](README.es.md)

# Processing parts on AWS

This lab brings the producer–consumer pattern from the Python simulation to AWS. Each message represents a part at a production stage. The lab processes a part by validating its event and logging the stage.

```mermaid
flowchart LR
    CLI["AWS CLI"] --> SQS["SQS parts queue"]
    SQS --> Lambda["Event validation in Lambda"]
    Lambda --> CW["CloudWatch Logs"]
    SQS --> DLQ["SQS dead-letter queue"]
```

The function reports failures for individual messages, so Lambda can acknowledge successful items in a batch and retry the failed ones. After five unsuccessful receives, SQS sends the message to the dead-letter queue. A standard queue can deliver duplicate messages. Since this lab only writes logs, a duplicate delivery can add an extra log entry. A version that stores results should use an idempotency key for each event. [Using Lambda with Amazon SQS](https://docs.aws.amazon.com/lambda/latest/dg/with-sqs.html)

The AWS SAM template creates both queues with SQS-managed encryption and a log group with seven-day retention. The function can read and consume messages from the main queue and write to its log group.

## Run the tests locally

Run this command from `aws-lab` with Python 3.12. The processor tests use only the Python standard library.

```sh
python -m unittest discover -s tests -v
```

## Deploy

Use AWS CLI v2 and AWS SAM CLI with credentials configured for a lab account. The identity you deploy with needs permission to create the resources in the template, including the function's IAM role. The commands use `us-east-1` as an example. If you use a different Region, update all the commands. Deployed resources can incur charges. [Deploying with AWS SAM](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/using-sam-cli-deploy.html)

From `aws-lab`, validate the template and run the guided deployment.

```sh
sam validate --lint --region us-east-1
sam deploy --guided --stack-name linha-producao-lab --region us-east-1 --capabilities CAPABILITY_IAM
aws cloudformation describe-stacks --stack-name linha-producao-lab --region us-east-1 --query "Stacks[0].Outputs" --output table
```

`CAPABILITY_IAM` acknowledges that CloudFormation will create the execution role. The deployment can package the function directly because the code uses only the Python standard library.

## Test the message flow

Replace `QUEUE_URL`, `FAILED_QUEUE_URL`, and `LOG_GROUP_NAME` with the `QueueUrl`, `FailedQueueUrl`, and `LogGroupName` values returned by the stack. Run the commands from `aws-lab`.

```sh
aws sqs send-message --region us-east-1 --queue-url "QUEUE_URL" --message-body file://examples/peca-valida.json
aws sqs send-message --region us-east-1 --queue-url "QUEUE_URL" --message-body file://examples/peca-invalida.json
aws logs tail "LOG_GROUP_NAME" --region us-east-1 --since 10m
```

Look for `peca_processada` in the logs for the first message and `falha_validacao` for the second. Compare the log's `message_id` with the `MessageId` returned by the send command. If the logs have yet to appear, wait for the queue to be polled again and repeat the log command.

Allow a few minutes for retries of the invalid message. Then poll the dead-letter queue and check the message body.

```sh
aws sqs receive-message --region us-east-1 --queue-url "FAILED_QUEUE_URL" --wait-time-seconds 10
```

The Amazon SQS metric `ApproximateNumberOfMessagesVisible` in CloudWatch can also show whether messages have accumulated in the dead-letter queue. [Amazon SQS metrics](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-available-cloudwatch-metrics.html)

## Remove resources

```sh
sam delete --stack-name linha-producao-lab --region us-east-1
```
