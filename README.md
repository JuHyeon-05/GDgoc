# 나의 포트폴리오 (C&C 오픈세션 실습)

GDGoC 대전대학교 Collect & Create(C&C) 2026 오픈세션 실습 저장소입니다.

- **1차 실습**: 템플릿 하나를 골라 `docs` 폴더에 포트폴리오 웹사이트를 만들고, GitHub Pages로 배포합니다.
- **2차 실습**: 웹에서 정보를 모아 Discord로 알림을 보내는 프로그램과 GitHub Actions 워크플로를 추가합니다.

실습 방법은 운영진이 공유한 실습 자료를 따라 주세요.

## 포트폴리오 템플릿

1차 실습 2단계에서 아래 네 가지 중 하나를 고릅니다. 내용 칸은 모두 같고, 배치와 분위기가 다릅니다.

| terminal | sticker |
| --- | --- |
| ![terminal](.agents/skills/portfolio/templates/terminal/preview.png) | ![sticker](.agents/skills/portfolio/templates/sticker/preview.png) |
| 터미널 세션처럼 명령과 출력이 이어지는 배치 | 크기가 다른 타일과 스티커 카드 |

| magazine | sidebar |
| --- | --- |
| ![magazine](.agents/skills/portfolio/templates/magazine/preview.png) | ![sidebar](.agents/skills/portfolio/templates/sidebar/preview.png) |
| 신문 1면처럼 제호와 여러 단 기사 | 왼쪽 프로필 고정, 오른쪽 내용 스크롤 |

## 폴더 구조

```text
.
├── docs/                      # GitHub Pages로 공개되는 사이트 (처음에는 .nojekyll만 있음)
├── .agents/skills/
│   ├── portfolio/             # 템플릿 4종과 채우는 방법 (AI 에이전트용)
│   └── deploy-pages/          # "페이지 배포해줘" 순서 (AI 에이전트용)
├── AGENTS.md                  # AI 에이전트가 먼저 읽는 공통 규칙
└── .env.example               # 2차 실습에서 쓰는 설정 예시
```

## 라이선스

[LICENSE](LICENSE)(MIT)는 템플릿 코드에 적용돼요. 내가 쓴 소개·프로젝트 내용의 권리는 나에게 있고, 원하면 LICENSE의 이름을 내 이름으로 바꿔도 돼요.

템플릿 색 일부는 Hallmark 테마를 참고했습니다. 자세한 내용은 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)를 보세요.

## GeekNews Discord 알림

GeekNews RSS에서 수집해 둔 `collected.json`의 제목, 링크, 게시 시각 5건을 Discord 웹후크로 보내는 실습입니다. 알림 실행 시 새로 수집하지 않습니다. FeedBurner로 이동한 피드의 robots.txt가 HTML을 반환해 이용 허용 여부는 확인하지 못했습니다. 수집 조건은 [DATA_LICENSE.md](DATA_LICENSE.md), 실제 확인 결과는 [TEST_REPORT.md](TEST_REPORT.md)를 참고하세요.

### 로컬 실행

Python 3.12를 설치한 뒤 PowerShell에서 저장소 폴더를 열고 다음을 실행합니다.

```powershell
python -m pip install -r requirements.txt
python -X utf8 discord_bot.py
```

기본 실행은 전송하지 않는 미리보기입니다. 실제 전송을 원할 때만 `.env`에 `DISCORD_WEBHOOK_URL`을 설정하고 `python -X utf8 discord_bot.py --send`를 실행하세요. `.env`는 커밋하지 않습니다. 값은 파일이 없을 때만 같은 이름의 환경 변수에서 읽습니다.

### GitHub Actions 수동 실행

1. 필요한 파일을 커밋하고 GitHub 저장소에 푸시합니다. `.env`는 포함하지 않습니다.
2. GitHub 저장소의 **Settings → Secrets and variables → Actions → New repository secret**에서 `DISCORD_WEBHOOK_URL`을 등록합니다. 값은 Discord에서 발급한 웹후크 주소입니다.
3. **Actions → Discord 알림 → Run workflow**를 선택해 실행합니다. 저장소에 이미 저장된 `collected.json`을 전송하며 새 소식을 수집하지 않습니다.
4. 실행 로그에서 결과를 확인하고 Discord 채널에 5건이 보이는지 확인합니다. 전송 결과가 불확실하면 채널을 먼저 확인해 중복을 피하세요.

### 자주 나는 오류

- 웹후크가 설정되지 않음: 로컬 `.env` 또는 GitHub Repository Secrets의 이름과 설정 여부를 확인하세요.
- HTTP 401 또는 404: 웹후크를 새로 만들고 설정을 바꾸세요.
- HTTP 429: 안내된 시간만큼 기다린 뒤 직접 다시 실행하세요. 자동 재전송하지 않습니다.
- 전송 결과 확인 불가: 채널에 도착했는지 먼저 확인하세요. 자동 재전송하지 않습니다.
- 메시지 준비 실패: `collected.json`의 필수 정보와 5건을 확인하세요.

다음 과제: 예약 실행으로 매일 자동 알림 받기 (수집처 이용 조건 확인 후)
