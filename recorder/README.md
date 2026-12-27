# 골프차곡 녹화 서버

앱의 **📤 공유하기** 버튼을 누르면, 이 서버가 화면 없는 브라우저로 앱을 열어
카카오 위성지도 위에서 그 홀의 샷을 재생하며 녹화하고, mp4(720×1280)로 돌려줍니다.
영상은 서버에 남기지 않고 바로 지웁니다. 화면 오른쪽 아래 Kakao 로고가 그대로 들어갑니다.

## 구글 클라우드 런에 설치

구글 클라우드 콘솔(https://console.cloud.google.com)에서 오른쪽 위 **Cloud Shell** 아이콘을 눌러 아래를 차례로 붙여 넣습니다.

```
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com
git clone https://github.com/cjswizard/golf-shot-record.git && cd golf-shot-record/recorder
gcloud run deploy golf-rec --source . --region asia-northeast3 --allow-unauthenticated \
  --cpu 2 --memory 2Gi --concurrency 1 --max-instances 2 --min-instances 0 --timeout 120 --cpu-boost
```

끝나면 `Service URL: https://golf-rec-....run.app` 이 나옵니다. 이 주소를 앱의 `REC_URL` 에 넣으면 됩니다.

## 비용을 줄이는 설정
- `--min-instances 0`: 요청이 없으면 서버가 꺼져 0원
- `--max-instances 2`, `--concurrency 1`: 동시에 2개까지만 녹화 (과금 상한)
- 영상 720×1280·초당 30장, 홀당 약 15~19초. 시계를 멈추고 한 장씩 찍어서 서버가 느려도 끊기지 않음 (서버 사용 약 50초)
- 같은 홀을 다시 공유할 때는 폰에 보관된 영상을 써서 서버를 부르지 않음
- 앱 주소(https://cjswizard.github.io)에서 온 요청만 받음 (`ALLOW_ORIGIN`)
