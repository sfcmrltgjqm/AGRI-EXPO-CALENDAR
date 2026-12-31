# AGRI EXPO · 2027

국내외 농업·스마트팜 박람회 달력. HTML/CSS/JavaScript와 Python 표준 라이브러리만 사용합니다. 별도의 Node, npm, pnpm, API 키, pip 설치가 필요 없습니다.

## 1. Mac에서 지금 바로 열기

1. ZIP 전체 압축을 풉니다.
2. 폴더 **AGRI-EXPO-CALENDAR**를 열고 **index.html** 파일을 더블클릭합니다.
3. 초기 데이터 50건과 연간·월간 달력, 검색/필터, 목록, 상세 정보·출처, 변경 이력을 확인합니다. 파일 하나만 떼어 이동하면 화면과 데이터가 연결되지 않을 수 있으므로 폴더 전체를 보관합니다.
4. 다운로드한 로컬 HTML은 그대로 유지됩니다. 클라우드에서 자동 갱신된 최신 정보를 보려면 아래 절차를 완료하고 GitHub Pages 주소를 사용해야 합니다.

이전 프로젝트에서 공식 및 보조 출처 등을 조사한 47건과 직접 공식 확인한 해외 행사 3건을 초기 데이터로 사용했습니다. 삭제하신 이전 폴더나 원본 파일에는 영향을 주지 않습니다. 브라우저에서 직접 수정하는 기능은 새 버전에서 공유 데이터와 충돌하지 않도록 제외했습니다.

## 2. GitHub Desktop (최초 한 번)

1. GitHub Desktop 실행 및 GitHub 계정 로그인.
2. File > Add Local Repository를 선택합니다.
3. **Choose…**를 눌러 압축을 푼 AGRI-EXPO-CALENDAR 폴더 자체를 선택합니다. `index.html` 파일 하나가 아닙니다.
4. Git 저장소가 아니라는 안내가 표시되면 표시된 **create a repository** 링크를 선택합니다. 경로가 원래 폴더를 가리키는지 확인하고 Name이 AGRI-EXPO-CALENDAR인지 확인합니다. 불필요하게 하위 폴더를 하나 더 만들지 않도록 합니다. 기본 브랜치는 main을 사용합니다.
5. 저장소를 만든 후 파일들이 Changes에 보인다면 Summary에 Initial calendar를 입력하고 Commit to main 클릭. 이미 초기 커밋이 생성되었으면 다음 단계로 이동합니다.
6. Publish repository 버튼을 눌러 이름을 확인합니다. GitHub Free의 일반적인 Pages 기능은 공개 저장소에서 제공됩니다. 공개로 만들면 소스와 공개 박람회 데이터 및 사이트가 인터넷에 공개되므로, 사용자가 공개해도 괜찮다고 확인한 경우에만 Keep this code private 체크를 해제합니다. 비공개 사용이 필요하면 일단 private 유지 후 요금제와 접근 제한을 검토합니다.
7. Publish Repository 클릭.

## 3. GitHub 웹사이트에서 최초 배포

1. GitHub 저장소 웹 화면 > Settings > Pages.
2. Build and deployment > Source를 GitHub Actions로 선택합니다. 자동 배포용 워크플로가 프로젝트에 들어 있습니다.
3. 상단 Actions > AGRI EXPO 자동 업데이트 및 배포 > Run workflow > main > Run workflow를 눌러 수동 실행합니다.
4. 첫 push는 HTML 빌드와 배포만 시도하므로 Pages 설정 전 실패해도 괜찮습니다. Pages의 Source를 설정하고 수동 실행하세요.
5. 성공 후 Settings > Pages > Visit site로 열어 북마크합니다. 이 주소가 자동 업데이트되는 웹사이트입니다.
6. GitHub의 조직 정책이나 저장소 브랜치 보호로 자동 커밋이 제한되는 경우 관리자 설정을 확인해야 합니다. repo의 작업 로그가 오류를 보여주면 화면을 캡처하여 문의하세요.

## 4. 자동 업데이트의 실제 동작

매일 09:15 KST에 GitHub Actions가 실행됩니다(서버 부하에 따라 지연될 수 있음). 공개 저장소에서 장기간 활동이 없으면 예약 실행이 비활성화될 수 있습니다. GitHub 서버에서 실행되므로 Mac을 켜둘 필요는 없습니다.

- data/events.json : 유일한 원본 데이터, 변경 전후 기록.
- data/sources.json : 34개 공식 출처 조사 규칙(같은 홈페이지에 복수 규칙 포함). 3개 전시장 일정 목록에 연결된 농업 관련 상세 페이지도 탐색합니다.
- scripts/update_events.py : 명시된 공식 HTTPS 도메인에서 robots.txt를 준수하여 수집합니다. 알려진 날짜 표현 또는 구조화된 행사 데이터만 검증합니다. 날짜/출처 충돌, 접근 불가, 미지원 HTML은 기존 데이터를 보존합니다. 취소나 일정 미확정처럼 추정이 필요한 변경은 자동 삭제하지 않습니다.
- scripts/build.py : HTML에서 읽을 수 있는 data/events.js를 생성하고 dist에 배포 파일을 모읍니다.
- data/latest-run.json : 최근 실행 결과 및 조사 실패·미확인 정보. 이전 보고서는 Git 변경 이력으로 확인할 수 있습니다.
- .github/workflows/update.yml : 테스트, 자동 수집, 빌드, 커밋 및 GitHub Pages 배포.

공식 출처에서 확인된 자료만 적용합니다. 다만 설정된 공식 홈페이지 및 연결 링크를 대상으로 하므로 인터넷 전체 검색이 아닙니다. 자바스크립트 렌더링 전용 페이지, PDF, 이미지, 차단 페이지 등은 자동 수집을 하지 못할 수 있습니다. 처음부터 완벽한 전수조사 시스템은 아니며, 수집 대상과 사이트별 파싱 규칙을 필요에 따라 추가할 수 있습니다. 성공/부분 성공/실패 상태는 캘린더에 표시됩니다. 기준일은 2027년 행사입니다.

## 5. 개발자용 검증

```sh
python3 -m unittest discover -s tests -v
python3 scripts/update_events.py --dry-run
python3 scripts/update_events.py
python3 scripts/build.py
```

실행 테스트 12개 및 JavaScript 문법 확인을 통과했습니다. 실제 웹 수집과 GitHub 원격 배포는 최초 워크플로 실행 후 검증해야 합니다. 현재 환경의 네트워크/브라우저 접근 제약으로 실수집 및 실제 로컬 화면 검사는 완료하지 못했습니다.
