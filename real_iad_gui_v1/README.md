# REAL-IAD 5시점 AI 외관검사 GUI — 인터랙티브 시뮬레이터 v1

## 구성

- **인트로**: 1번 시안 기반 블루·실버 고급 산업용 5카메라 검사셀, 6프레임 GIF와 CSS 광학 스캔 애니메이션, C1~C5 순차 활성화, 진행률, 자동 진입.
- **검사 스튜디오**: 5카메라 선택, 메인 3분할 시각화(원본/이상 히트맵/결함 위치), 모의 검사 OK/NG, C1~C5 점수.
- **이미지 업로드**: 각 카메라별 사용자 이미지 미리보기, 삭제. **업로드된 이미지에는 가상 히트맵/BBox를 표시하지 않음.**
- **검사 이력**: 브라우저 localStorage 안에 **SIMULATION** 기록만 저장 및 삭제 (DB와 무관).
- **시스템 연결**: FastAPI의 `openapi.json`를 읽어 실제 API 접근 상태와 엔드포인트를 검증. 이외 API 호출/AI 추론은 연결되어 있지 않음.

### 바로 시연하기 — 설치 불필요

압축파일을 풀고 **`index.html`** 파일을 브라우저에서 엽니다. 모든 GUI 데모 기능은 오프라인에서 작동합니다. 인터넷이 안 되면 Google Font 대신 시스템 기본 폰트를 사용합니다.

**중요:** 화면의 OK/NG, 0.913 같은 점수, 히트맵/BBox, "시점별" 사진들은 **연출용 가상 데이터**입니다. 실제 카메라 5시점 영상이나 모델 추론이 아닙니다.

### Vite로 실행하기 — 새 프로젝트일 때

```bash
cd real_iad_gui_v1
npm install
npm run dev
# http://localhost:5173
```

### 기존 `inspection-gui` 프로젝트에 적용하기

1. 기존 `inspection-gui` 폴더를 백업하세요.
2. 제공 ZIP에서 `index.html`, `app.js`, `style.css`, `assets/`를 기존 프로젝트의 **루트 폴더**로 복사합니다. 기존 `src/`는 삭제하지 마세요. 새 HTML은 `app.js`를 읽으므로 이전 React App.jsx는 현재 화면에 사용되지 않습니다.
3. 기존 프로젝트의 `package.json`과 `node_modules`는 그대로 유지하며 `npm run dev`를 실행합니다.
4. `/backend/openapi.json` 프록시를 쓸 경우, ZIP의 `vite.config.js`를 기존 Vite 구성과 병합하세요. 기존에 `vite.config.ts`가 있다면 설정 파일이 중복되지 않게 **기존 파일에 `server.proxy`만 추가**해야 합니다.
5. 서버 주소는 `.env`의 `VITE_API_BASE_URL`을 실제 FastAPI 서버 주소로 지정하고 Vite를 재시작하세요. 처음 화면의 기본 서버 주소는 `http://192.168.20.164:8000`이며 서버에 연결됐다고 가정하지 않습니다.

이 버전은 *React 컴포넌트 버전이 아닌 독립 Vanilla JS GUI*입니다. 현재 프로젝트를 React 구조로 유지해야 한다면 상태/컴포넌트를 React로 옮기는 후속 작업이 필요합니다. 기존 파일을 덮어쓰기 전에 이를 고려하세요.

### API 연동의 현재 경계

- `서버 연결 테스트`: GET `/backend/openapi.json` 또는 지정 서버 `/openapi.json` 요청 → 성공 시 목록 표시
- `검사 시뮬레이션`: **백엔드 요청 없음**. 5개 채널에 가상 점수를 생성하는 프런트엔드 전용 데모.
- 실제 검사 API, 이미지 요청 방식, 응답 형식은 확인되지 않았으므로 임의의 POST 요청을 보내지 않음.

### 파일 구성

```text
real_iad_gui_v1/
├── index.html
├── style.css
├── app.js
├── assets/
│   └── inspection-cell.gif         # 사용자가 선택한 1번 시안의 실제 6프레임 GIF 애니메이션
│   └── inspection-cell-still.png # 검사 워크스페이스용 정지 프레임
├── package.json
├── vite.config.js
├── .env.example
└── README.md
```

### 다음 단계

FastAPI Swagger `/docs` 또는 OpenAPI JSON에서 실제 검사 엔드포인트의 경로·request schema·response schema를 확인한 후 시뮬레이션과 별도의 `실제 검사` 액션을 추가합니다. 5시점 제품 통합 OK/NG 판정 정책은 알고리즘 기준/운영 기준 확정 후 구현합니다.
