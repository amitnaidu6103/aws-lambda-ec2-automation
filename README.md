# EC2 Start/Stop Automation with Lambda, EventBridge and SNS

## What the original PDF documents
The original `task_lambda` Python 3.9 function iterates over three hard-coded EC2 instance IDs, checks their state, starts stopped instances and stops running instances, then publishes a notification to SNS. It uses an IAM execution role, SNS email/SMS subscriptions and an EventBridge rule targeting Lambda. The PDF also includes a second event-driven snippet that reads `instance-id` and `state` from an EventBridge event.

## Architecture
```mermaid
flowchart TD
  EB[Amazon EventBridge schedule] --> L[AWS Lambda - Python / Boto3]
  L --> EC2[Amazon EC2 API]
  L --> SNS[Amazon SNS topic]
  SNS --> E[Email subscription]
  SNS --> SMS[SMS subscription]
  IAM[IAM execution role: scoped EC2 + SNS permissions] -. assumed by .-> L
  EC2 --> R[Start / Stop instance state]
```

## Deploy
1. Create an SNS topic and confirm an email subscription (SMS is optional and may incur charges).
2. Create a Lambda execution role with least-privilege `ec2:DescribeInstances`, `ec2:StartInstances`, `ec2:StopInstances` scoped to the intended instance ARNs, plus `sns:Publish` scoped to the topic ARN.
3. Set environment variables `INSTANCE_IDS` (comma-separated) and `SNS_TOPIC_ARN`.
4. Deploy `src/lambda_function.py` to Lambda (Python 3.12 runtime is a modern replacement for the PDF's Python 3.9).
5. Create an EventBridge Scheduler schedule or EventBridge rule to invoke the function at the intended time. Grant EventBridge permission to invoke Lambda.
6. Test with one non-production EC2 instance first. Inspect CloudWatch Logs and SNS delivery.

## Safety
The PDF's original toggle logic can unexpectedly start instances that were intentionally stopped. The default implementation here is explicit `ACTION=stop` or `ACTION=start`; it does not toggle. Set `ACTION` deliberately and restrict the instance allow-list. Avoid attaching `AmazonEC2FullAccess` / `AmazonSNSFullAccess` in production.
