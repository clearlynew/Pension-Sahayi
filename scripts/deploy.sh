#!/usr/bin/env bash
# Redeploy the live site: pull the latest main on the EC2 instance, rebuild the container, clear the CloudFront cache, check health.
#
#   scripts/deploy.sh                 # instance id and URL come from `terraform output` in infra/
#   INSTANCE_ID=i-... scripts/deploy.sh
#
# Needs the AWS CLI signed in to the account that runs the site. Push your commits first: the instance pulls from GitHub.
set -euo pipefail

REGION="${AWS_REGION_DEPLOY:-ap-south-1}"
cd "$(dirname "$0")/.."

tf_out() { terraform -chdir=infra output -raw "$1" 2>/dev/null || true; }
INSTANCE_ID="${INSTANCE_ID:-$(tf_out instance_id)}"
URL="${SITE_URL:-$(tf_out url)}"
[ -n "$INSTANCE_ID" ] || { echo "No instance id: set INSTANCE_ID or run from a checkout with infra/ state." >&2; exit 1; }

echo "Deploying to $INSTANCE_ID ($REGION)..."
CMD_ID=$(aws ssm send-command --region "$REGION" --instance-ids "$INSTANCE_ID" --document-name AWS-RunShellScript \
  --comment "pension-sahayi deploy" \
  --parameters 'commands=["set -e","cd /opt/app","git pull --ff-only","docker compose up -d --build","docker image prune -f"]' \
  --query Command.CommandId --output text)

# the image build takes a few minutes; `ssm wait` gives up after ~100 s, so poll instead
for _ in $(seq 1 90); do
  STATUS=$(aws ssm get-command-invocation --region "$REGION" --command-id "$CMD_ID" --instance-id "$INSTANCE_ID" \
    --query Status --output text 2>/dev/null || echo Pending)
  case "$STATUS" in
    Success) break ;;
    Failed|Cancelled|TimedOut)
      aws ssm get-command-invocation --region "$REGION" --command-id "$CMD_ID" --instance-id "$INSTANCE_ID" \
        --query StandardErrorContent --output text >&2
      echo "Deploy $STATUS." >&2; exit 1 ;;
  esac
  sleep 10
done
[ "$STATUS" = Success ] || { echo "Deploy still running after 15 minutes; check SSM command $CMD_ID." >&2; exit 1; }
echo "Container rebuilt."

DIST_ID=$(aws cloudfront list-distributions --query "DistributionList.Items[?Comment=='Pension Sahayi'].Id | [0]" --output text)
if [ -n "$DIST_ID" ] && [ "$DIST_ID" != None ]; then
  aws cloudfront create-invalidation --distribution-id "$DIST_ID" --paths "/" "/static/*" --query Invalidation.Id --output text >/dev/null
  echo "CloudFront cache cleared ($DIST_ID)."
fi

if [ -n "$URL" ]; then
  for _ in $(seq 1 12); do
    if curl -fsS --max-time 5 "$URL/api/health" >/dev/null; then echo "Healthy: $URL"; exit 0; fi
    sleep 5
  done
  echo "Health check failed: $URL/api/health" >&2; exit 1
fi
