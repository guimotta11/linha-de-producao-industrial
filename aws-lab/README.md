**English** · [Português](README.pt-BR.md) · [Español](README.es.md)

# Processing parts on AWS

This lab brings the producer–consumer pattern from the Python simulation to AWS. Each message represents a part at a production stage. The lab processes a part by validating its event and logging the stage.

```mermaid
flowchart LR
    CLI["AWS CLI"] --> SQS["SQS parts queue"]
    SQS --> Lambda["Event validation in Lambda"]
    Lambda --> CW["CloudWatch Logs"]
    SQS --> DLQ["SQS dead-letter queue"]
    DLQ --> Alarm["CloudWatch alarm"]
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

Use a dedicated lab with empty queues. Replace `ALARM_NAME` with the `FailedQueueAlarmName` stack output. Confirm the alarm is `OK` before sending the examples. A new alarm can start in `INSUFFICIENT_DATA`.

```sh
aws cloudwatch describe-alarms --region us-east-1 --alarm-names "ALARM_NAME" --query "MetricAlarms[0].StateValue" --output text
```

Replace `QUEUE_URL`, `FAILED_QUEUE_URL`, and `LOG_GROUP_NAME` with the `QueueUrl`, `FailedQueueUrl`, and `LogGroupName` values returned by the stack. Run the commands from `aws-lab`.

```sh
aws sqs send-message --region us-east-1 --queue-url "QUEUE_URL" --message-body file://examples/peca-valida.json
aws sqs send-message --region us-east-1 --queue-url "QUEUE_URL" --message-body file://examples/peca-invalida.json
aws logs tail "LOG_GROUP_NAME" --region us-east-1 --since 10m
```

Look for `peca_processada` in the logs for the first message and `falha_validacao` for the second. Compare the log's `message_id` with the `MessageId` returned by the send command. If the logs have yet to appear, wait for the queue to be polled again and repeat the log command.

## Monitor the dead-letter queue and recover a part

After five unsuccessful receives, SQS moves the invalid message to the dead-letter queue (DLQ). CloudWatch evaluates the maximum of `ApproximateNumberOfMessagesVisible` for that queue every 60 seconds. A value of at least 1 triggers `ALARM`. Missing data counts as non-breaching. Check the alarm history and wait for `ALARM` before receiving the message. Metrics can take several minutes to appear. [CloudWatch alarm for the DLQ](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/dead-letter-queues-alarms-cloudwatch.html)

```sh
aws cloudwatch describe-alarm-history --region us-east-1 --alarm-name "ALARM_NAME" --history-item-type StateUpdate --query "AlarmHistoryItems[].[Timestamp,HistorySummary]" --output table
aws cloudwatch describe-alarms --region us-east-1 --alarm-names "ALARM_NAME" --query "MetricAlarms[0].StateValue" --output text
```

Receiving the message hides it for five minutes. That alone can return the alarm to `OK`. Confirm that `MessageId` matches the original send and that the body is the invalid example. Save the current `ReceiptHandle` as `RECEIPT_HANDLE`. Use the original ID in place of `ORIGINAL_ID` to find the validation failure.

```sh
aws sqs receive-message --region us-east-1 --queue-url "FAILED_QUEUE_URL" --wait-time-seconds 10 --visibility-timeout 300 --max-number-of-messages 1
aws logs filter-log-events --region us-east-1 --log-group-name "LOG_GROUP_NAME" --filter-pattern '"ORIGINAL_ID"' --query "events[].message"
```

The stage `desconhecida` is invalid. The corrected example keeps `peca-002` and uses `inspecao`. Send it to the main queue once. Replace `CORRECTED_ID` with the **new** `MessageId` and verify that the logs show `peca_processada` for `peca-002` at `inspecao`. Repeat only the log query if the entry is delayed.

```sh
aws sqs send-message --region us-east-1 --queue-url "QUEUE_URL" --message-body file://examples/peca-corrigida.json
aws logs filter-log-events --region us-east-1 --log-group-name "LOG_GROUP_NAME" --filter-pattern '"CORRECTED_ID"' --query "events[].message"
```

Only after confirming success, delete the original from the DLQ using its current receipt handle. If the visibility timeout expired, receive it again and verify the ID before using the new handle. If processing is uncertain, keep the original and investigate before resending.

```sh
aws sqs delete-message --region us-east-1 --queue-url "FAILED_QUEUE_URL" --receipt-handle "RECEIPT_HANDLE"
aws sqs get-queue-attributes --region us-east-1 --queue-url "FAILED_QUEUE_URL" --attribute-names ApproximateNumberOfMessages ApproximateNumberOfMessagesNotVisible
aws cloudwatch describe-alarms --region us-east-1 --alarm-names "ALARM_NAME" --query "MetricAlarms[0].StateValue" --output text
```

Check that both DLQ counts are zero and that the alarm returns to `OK`. A standard queue can deliver duplicates. For a processor failure, fix the processor first and then consider redrive. SQS redrive cannot edit an invalid payload. [SQS redrive](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-configure-dead-letter-queue-redrive.html)

## Remove resources

```sh
sam delete --stack-name linha-producao-lab --region us-east-1
```
