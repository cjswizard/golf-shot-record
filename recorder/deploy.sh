#!/bin/bash
# 골프차곡 녹화 서버 설치 (Cloud Shell에서: curl -sL .../recorder/deploy.sh | bash)
set -e
P=$(gcloud config get-value project 2>/dev/null)
R=asia-northeast3
echo "== 프로젝트: $P"
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com billingbudgets.googleapis.com
# 새 프로젝트는 빌드용 기본 서비스 계정에 권한이 없어서, Cloud Run 빌더 역할을 줌 (구글 안내대로)
PN=$(gcloud projects describe $P --format='value(projectNumber)')
gcloud projects add-iam-policy-binding $P --member=serviceAccount:$PN-compute@developer.gserviceaccount.com \
  --role=roles/run.builder --condition=None --quiet >/dev/null && echo "== 빌드 권한 설정" && sleep 40
rm -rf ~/golf-shot-record && git clone -q --depth 1 https://github.com/cjswizard/golf-shot-record.git ~/golf-shot-record
cd ~/golf-shot-record/recorder
gcloud run deploy golf-rec --source . --region $R --allow-unauthenticated \
  --cpu 2 --memory 2Gi --concurrency 1 --max-instances 2 --min-instances 0 --timeout 180 --cpu-boost --quiet
URL=$(gcloud run services describe golf-rec --region $R --format='value(status.url)')
# 예산 알림: 월 1,000원의 50%·100%에서 메일
BA=$(gcloud billing projects describe $P --format='value(billingAccountName)' | sed 's#billingAccounts/##')
if [ -n "$BA" ] && ! gcloud billing budgets list --billing-account=$BA --format='value(displayName)' 2>/dev/null | grep -q golfchagok; then
  gcloud billing budgets create --billing-account=$BA --display-name=golfchagok --budget-amount=1000KRW \
    --threshold-rule=percent=0.5 --threshold-rule=percent=1.0 >/dev/null && echo "== 예산 알림 1,000원 설정" || echo "== 예산 알림은 설정하지 못했어요"
fi
curl -s -o /dev/null -w "== 서버 응답: %{http_code}\n" "$URL/"
echo "REC_URL=$URL"
