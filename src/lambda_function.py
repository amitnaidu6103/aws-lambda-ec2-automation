import json
import logging
import os

import boto3
from botocore.exceptions import ClientError

log = logging.getLogger()
log.setLevel(logging.INFO)

ec2 = boto3.client("ec2")
sns = boto3.client("sns")


def lambda_handler(event, context):
    instance_ids = [x.strip() for x in os.environ["INSTANCE_IDS"].split(",") if x.strip()]
    action = os.environ.get("ACTION", "stop").lower()
    topic_arn = os.environ["SNS_TOPIC_ARN"]

    if not instance_ids:
        raise ValueError("INSTANCE_IDS must contain at least one EC2 instance ID")
    if action not in {"start", "stop"}:
        raise ValueError("ACTION must be 'start' or 'stop'")

    results = []
    for instance_id in instance_ids:
        try:
            response = ec2.describe_instances(InstanceIds=[instance_id])
            instances = [i for reservation in response["Reservations"] for i in reservation["Instances"]]
            if not instances:
                raise ValueError(f"Instance not found: {instance_id}")
            state = instances[0]["State"]["Name"]

            if action == "stop" and state == "running":
                ec2.stop_instances(InstanceIds=[instance_id])
                message = f"{instance_id}: stop requested (was running)"
            elif action == "start" and state == "stopped":
                ec2.start_instances(InstanceIds=[instance_id])
                message = f"{instance_id}: start requested (was stopped)"
            else:
                message = f"{instance_id}: no action; current state is {state}"

            results.append({"instance_id": instance_id, "message": message})
        except (ClientError, ValueError) as exc:
            log.exception("Failed to process %s", instance_id)
            results.append({"instance_id": instance_id, "error": str(exc)})

    summary = "\n".join(item.get("message", item.get("error", "")) for item in results)
    sns.publish(TopicArn=topic_arn, Subject=f"EC2 {action} automation result", Message=summary)
    return {"statusCode": 200, "body": json.dumps(results)}
