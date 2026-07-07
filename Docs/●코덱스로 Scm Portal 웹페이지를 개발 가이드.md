<img src="https://r2cdn.perplexity.ai/pplx-full-logo-primary-dark%402x.png" style="height:64px;margin-right:32px"/>

# 조사한 모든 내용을 참조하여 코덱스로 Scm Portal 웹페이지를 개발하려고 한다. 바이브 코딩 시나리오에 맞게 조사내용을 정리하여  용도 및 기능에 맞는 md 파일 로 구분 생성한다.

아래처럼 **SCM Portal용 문서 뼈대**를 용도별 MD 파일로 나누는 구성이 가장 적합합니다. Streamlit 멀티페이지 구조와 운영용 분리 원칙에 맞춰 `pages/`, `src/`, `docs/`를 분리하는 방식이 권장됩니다.[^1][^2][^3]

## 생성할 MD 파일 구성

```text
docs/
├── 00_project-overview.md
├── 01_user-roles-and-goals.md
├── 02_kpi-specification.md
├── 03_dashboard-layout.md
├── 04_chart-selection-guide.md
├── 05_streamlit-architecture.md
├── 06_mvp-implementation.md
├── 07-codex-workflow.md
├── 08_prompt-pack.md
├── 09_folder-map.md
└── 10_final-checklist.md
```


## 각 파일 용도

| 파일 | 용도 |
| :-- | :-- |
| `00_project-overview.md` | SCM Portal 전체 목표와 범위 정의 |
| `01_user-roles-and-goals.md` | 경영진/계획자/운영자별 목적 정리 |
| `02_kpi-specification.md` | 핵심 KPI, 임계값, 카드 우선순위 정의 |
| `03_dashboard-layout.md` | 실행 대시보드 화면 구조 정의 |
| `04_chart-selection-guide.md` | KPI별 차트 선택 기준 정리 |
| `05_streamlit-architecture.md` | Streamlit 폴더/파일 구조 정의 |
| `06_mvp-implementation.md` | MVP 구현 범위와 제외 범위 정의 |
| `07-codex-workflow.md` | 바이브 코딩 방식의 작업 순서 정의 |
| `08_prompt-pack.md` | Codex에 넣을 프롬프트 모음 |
| `09_folder-map.md` | 실제 개발 폴더 맵 정리 |
| `10_final-checklist.md` | 구현 완료 체크리스트 |

## 바로 저장할 수 있는 MD 내용

아래는 각 파일에 넣을 수 있는 최소 초안입니다.

### `00_project-overview.md`

```md
# SCM Portal 프로젝트 개요

## 목적
- 전자제품 제조 SCM 의사결정 지원 웹포털 개발
- 경영진, 수요계획, 생산계획, SCM 운영자별 화면 분리
- 예외 기반 운영과 실시간 KPI 모니터링 제공

## 핵심 원칙
- 5초 내 상태 파악
- 3클릭 내 상세 접근
- 예외 우선 노출
- 역할 기반 화면 분리

## 주요 화면
- 운영 개요
- 수요예측 분석
- MPS 계획 모니터링
- KPI 추적
- 예외 관리
- 관리자 설정
```


### `01_user-roles-and-goals.md`

```md
# 사용자 역할과 목표

## 경영진
- 전사 SCM 상태 확인
- 핵심 KPI와 예외만 빠르게 파악

## 수요계획자
- 예측 정확도, 편향, 오차 분포 분석
- 예측 수정과 원인 탐색 수행

## 생산계획자
- MPS 계획 대비 실적 모니터링
- 변동률과 지연 원인 파악

## SCM 운영자
- 실시간 경보 대응
- 재고부족, 납기지연, Bullwhip 예외 처리
```


### `02_kpi-specification.md`

```md
# SCM KPI 정의

## 핵심 KPI
- 예측 정확도
- 예측 편향
- MPS 변동율
- 적기 출고율
- 재고 회전율
- Bullwhip 계수

## 권장 임계값
- 예측 정확도: 80% 미만 경고
- MPS 변동율: 15% 초과 경고
- 적기 출고율: 95% 미만 경고
- Bullwhip 계수: 2.0 초과 경고

## KPI 카드 배치
- 좌측 상단: 가장 중요한 KPI
- 상단 4개 카드: 경영진 요약
- 하단: 추이, 원인, 예외 연계
```


### `03_dashboard-layout.md`

```md
# 실행 대시보드 레이아웃

## 화면 구성
- Header
- Sidebar filter
- KPI cards
- Forecast vs actual chart
- MPS chart
- KPI trend chart
- Exception panel
- Change history table

## 레이아웃 우선순위
1. KPI 카드
2. 예외 경보
3. 추이 차트
4. 상세 테이블

## 반응형 규칙
- Desktop: 4열 KPI
- Tablet: 2열 KPI
- Mobile: 세로 스택
```


### `04_chart-selection-guide.md`

```md
# 차트 선택 가이드

## 추세
- 선 그래프
- 면적 그래프

## 비교
- 막대 그래프
- 가로 막대

## 분포
- 히스토그램
- 박스 플롯

## 관계
- 산점도

## 비율
- 파이 차트
- 트리맵

## SCM 권장 매핑
- 예측 정확도: 선 그래프, 히트맵
- 예측 편향: 면적 그래프
- MPS 변동율: 막대 + 선
- Bullwhip: 다중 선
- 적기 출고율: 게이지
```


### `05_streamlit-architecture.md`

```md
# Streamlit 아키텍처

## 디렉터리 원칙
- app.py를 진입점으로 사용
- pages/에 화면 분리
- src/components에 공통 UI
- src/services에 외부 연동
- src/data에 데이터 처리

## 핵심 파일
- app.py
- pages/01_home.py
- pages/02_demand_forecast.py
- pages/03_mps_monitoring.py
- pages/04_kpi_tracking.py
- pages/05_exceptions.py
```


### `06_mvp-implementation.md`

```md
# MVP 구현 전략

## 포함 기능
- 대시보드 홈
- 수요예측 차트
- MPS 차트
- KPI 추이 차트
- 예외 목록

## 제외 기능
- 인증/권한
- 실데이터 연동
- 고급 알림 워크플로우

## 목표
- 즉시 실행 가능
- 더미 데이터 기반
- 코드 단순성 우선
```


### `07-codex-workflow.md`

```md
# Codex 바이브 코딩 작업 방식

## 작업 단위
- 문서 먼저 생성
- 공통 구조 확정
- MVP 코드 작성
- 실데이터 연동
- 화면 확장

## 파일 생성 규칙
- 하나의 문서는 하나의 목적
- 파일명은 역할이 드러나게 작성
- 재사용 요소는 src로 분리

## 추천 순서
1. 프로젝트 개요
2. 역할 정의
3. KPI 정의
4. 화면 설계
5. 코드 뼈대
```


### `08_prompt-pack.md`

```md
# Codex 작업 프롬프트 팩

## 프롬프트 예시
- SCM 운영 개요 페이지를 Streamlit으로 작성해줘.
- KPI 카드와 Plotly 차트를 분리된 함수로 구현해줘.
- 예외 관리 화면에 경보 카드와 테이블을 추가해줘.
- pages 구조에 맞게 멀티페이지 앱으로 정리해줘.

## 개발 규칙
- 하드코딩 최소화
- 공통 함수 재사용
- 캐시 적용
- 더미 데이터와 실제 API 분리
```


### `09_folder-map.md`

```md
# 폴더 맵

## 루트
- app.py
- requirements.txt
- README.md

## pages
- 멀티페이지 화면

## src/components
- KPI 카드
- 차트
- 필터
- 경보

## src/services
- API client
- KPI service
- Alert service

## src/data
- 데이터 로더
- 변환 로직
- 스키마
```


### `10_final-checklist.md`

```md
# 최종 체크리스트

## 구조
- [ ] pages 분리
- [ ] components 분리
- [ ] services 분리
- [ ] data 분리

## 기능
- [ ] KPI 카드
- [ ] Forecast chart
- [ ] MPS chart
- [ ] KPI trend
- [ ] Exception panel

## 운영
- [ ] 캐시 적용
- [ ] 자동 갱신
- [ ] 에러 처리
- [ ] 배포 설정
```


## 바이브 코딩용 정리 방식

이 문서 세트는 다음 순서로 Codex에 투입하면 좋습니다.

1. `00_project-overview.md`로 목적 고정.
2. `01_user-roles-and-goals.md`로 화면 사용자 정의.
3. `02_kpi-specification.md`로 KPI 기준 고정.
4. `03_dashboard-layout.md`와 `04_chart-selection-guide.md`로 UI 설계 고정.
5. `05_streamlit-architecture.md`와 `06_mvp-implementation.md`로 코드 구조 고정.
6. `07-codex-workflow.md`와 `08_prompt-pack.md`로 생성 작업 방식 고정.
7. `09_folder-map.md`, `10_final-checklist.md`로 구현 검수.

## 바로 다음 단계

원하시면 다음 답변에서 제가 이 내용을 기준으로:

- `docs/` 폴더용 MD 파일 전체를 **하나씩 완성본으로 작성**해드리거나,
- **Codex에 바로 넣을 수 있는 작업 지시문 세트**로 재구성해드릴 수 있습니다.
<span style="display:none">[^10][^11][^4][^5][^6][^7][^8][^9]</span>

<div align="center">⁂</div>

[^1]: https://docs.streamlit.io/develop/concepts/multipage-apps/pages-directory

[^2]: https://discuss.streamlit.io/t/question-about-project-structure/28867

[^3]: https://docs.streamlit.io/get-started/fundamentals/additional-features

[^4]: https://skopx.com/resources/kpi-dashboards

[^5]: https://www.supplychainmarket.com/doc/logistics-control-tower-and-dashboard-service-0001

[^6]: https://msaqib-genai.medium.com/how-to-create-a-multi-page-app-in-streamlit-7f788e715db4

[^7]: https://cursa.app/en/page/analytics-dashboards-for-logistics-kpis-visual-design-and-decision-cadences

[^8]: https://www.awlindia.com/ai-blog/control-tower-logistics-real-time-supply-chain-visibility

[^9]: https://www.nunariq.com/blogs/supply-chain-control-tower-dashboard/

[^10]: https://www.edcs.co.in/blog/supply-chain-control-tower-in-sap-real-time-visibility-explained

[^11]: https://www.youtube.com/watch?v=MdjMC0PLJ2s

