#!/usr/bin/env bash
set -e

echo "=========================================================="
echo "🚀 Deploying OmniManuscript Studio (OMS) to Cloud Run"
echo "=========================================================="

gcloud run deploy omni-manuscript-studio \
  --source . \
  --platform managed \
  --region asia-northeast1 \
  --allow-unauthenticated \
  --memory 1Gi \
  --cpu 1 \
  --max-instances 2 \
  --set-env-vars DISABLE_AUTH=false

echo "=========================================================="
echo "🎉 Deployment Finished Successfully!"
echo "=========================================================="
