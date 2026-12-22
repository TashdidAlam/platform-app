#!/usr/bin/env bash
# Runs IMAGE in SERVICE and fails if ECS rolls the deployment back.
set -euo pipefail

aws ecs describe-task-definition --task-definition "$SERVICE" --query taskDefinition |
  jq --arg image "$IMAGE" '
    .containerDefinitions[0].image = $image
    | {family, taskRoleArn, executionRoleArn, networkMode, containerDefinitions, volumes,
       requiresCompatibilities, cpu, memory, runtimePlatform}' > task-definition.json

revision=$(aws ecs register-task-definition --cli-input-json file://task-definition.json \
  --query taskDefinition.taskDefinitionArn --output text)

aws ecs update-service --cluster "$CLUSTER" --service "$SERVICE" \
  --task-definition "$revision" --desired-count 1 > /dev/null
aws ecs wait services-stable --cluster "$CLUSTER" --services "$SERVICE"

running=$(aws ecs describe-services --cluster "$CLUSTER" --services "$SERVICE" \
  --query 'services[0].taskDefinition' --output text)
if [ "$running" != "$revision" ]; then
  echo "::error::The new version failed its health check, so ECS rolled back to ${running##*/}"
  exit 1
fi
echo "${revision##*/} is running"
