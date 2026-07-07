<img src="https://r2cdn.perplexity.ai/pplx-full-logo-primary-dark%402x.png" style="height:64px;margin-right:32px"/>

# Streamlit 애플리케이션의 운영 환경을 위한 폴더 및 파일 구조 제안

운영 환경에서는 `pages/`만 쓰는 단순 구조보다, **앱 진입점·공통 컴포넌트·데이터·서비스·설정·테스트를 분리한 모듈형 구조**가 유지보수에 유리합니다. Streamlit 배포 문서는 진입점 파일을 루트나 하위 폴더에 둘 수 있고, 설정은 `.streamlit/config.toml`에 두는 구성을 권장합니다. 또한 멀티페이지 앱은 `pages/` 디렉터리를 쓰는 방식이 표준이며, 대규모 앱에서는 `src/`, `components/`, `services/` 같은 분리를 함께 쓰는 사례가 많습니다.[^1][^2][^3][^4]

## 추천 구조

```text
scm-streamlit-app/
├── .streamlit/
│   └── config.toml
├── app.py
├── pages/
│   ├── 01_home.py
│   ├── 02_demand_forecast.py
│   ├── 03_mps_monitoring.py
│   ├── 04_kpi_tracking.py
│   ├── 05_exceptions.py
│   └── 99_admin.py
├── src/
│   ├── components/
│   │   ├── kpi_card.py
│   │   ├── charts.py
│   │   ├── filters.py
│   │   └── alerts.py
│   ├── services/
│   │   ├── api_client.py
│   │   ├── auth_service.py
│   │   ├── kpi_service.py
│   │   └── alert_service.py
│   ├── data/
│   │   ├── loaders.py
│   │   ├── transforms.py
│   │   └── schemas.py
│   ├── utils/
│   │   ├── constants.py
│   │   ├── cache.py
│   │   └── helpers.py
│   └── layouts/
│       ├── shell.py
│       └── sidebar.py
├── assets/
│   ├── logo.png
│   └── styles.css
├── tests/
│   ├── test_kpi_service.py
│   ├── test_transforms.py
│   └── test_api_client.py
├── requirements.txt
├── README.md
└── .env.example
```


## 폴더 역할

- `app.py`: Streamlit 진입점입니다. 전역 레이아웃, 인증 초기화, 공통 상태를 담당합니다.[^4][^1]
- `pages/`: 화면 단위 분리용 멀티페이지 폴더입니다. 홈, 예측, MPS, KPI, 예외관리처럼 업무 화면별로 나눕니다.[^2][^5]
- `src/components/`: 재사용 UI 조각입니다. KPI 카드, 차트 래퍼, 필터바, 알림 패널처럼 여러 페이지에서 공유하는 요소를 둡니다.[^6][^3]
- `src/services/`: ERP/MES/API 호출과 비즈니스 로직을 분리합니다. 이렇게 하면 UI 코드와 데이터 로직이 섞이지 않습니다.[^7][^6]
- `src/data/`: 데이터 로딩, 정제, 스키마 정의를 둡니다. 원천 데이터와 시각화용 데이터를 분리하기 좋습니다.[^6]
- `src/layouts/`: 공통 네비게이션, 헤더, 사이드바 같은 레이아웃을 중앙 관리합니다.
- `assets/`: 로고, 아이콘, 커스텀 CSS 같은 정적 리소스를 둡니다.[^6]
- `tests/`: 서비스와 변환 로직을 테스트합니다. 운영 환경에서는 필수에 가깝습니다.[^8]


## 운영용 설계 원칙

| 원칙 | 권장 방식 | 이유 |
| :-- | :-- | :-- |
| 진입점 단일화 | `app.py` 하나로 실행 | 배포와 로컬 실행이 단순해집니다 [^1][^4] |
| UI/로직 분리 | `pages/`와 `src/services/` 분리 | 유지보수성과 테스트성이 올라갑니다 [^6][^7] |
| 재사용 분리 | 공통 위젯은 `components/`로 | 페이지 중복을 줄입니다 [^3][^8] |
| 설정 외부화 | `.streamlit/config.toml`, `.env` | 환경별 값 관리가 쉬워집니다 [^1][^6] |
| 페이지 정렬 | `01_`, `02_` 같은 접두어 | 메뉴 순서를 안정적으로 유지합니다 [^2][^5] |

## SCM 대시보드에 맞춘 예시

- `01_home.py`: 경영진용 실행 대시보드.
- `02_demand_forecast.py`: 예측 정확도, 편향, 오차 분포 분석.
- `03_mps_monitoring.py`: 계획 vs 실제, MPS 변동 추적.
- `04_kpi_tracking.py`: 핵심 KPI 추이와 목표 대비 현황.
- `05_exceptions.py`: Bullwhip, 재고부족, 지연 경보 관리.
- `99_admin.py`: 권한, 알림, 데이터 연동 설정.


## 배포 관점 팁

- 로컬 실행은 저장소 루트에서 `streamlit run app.py` 형태가 가장 깔끔합니다.[^1][^4]
- 배포 시 의존성 파일은 루트에 두는 편이 안전합니다.[^1]
- 페이지가 많아지면 `pages/` 내부 파일에서 직접 API를 부르지 말고 `services/`를 통해 접근하세요.[^7][^6]
- Streamlit 앱이 커질수록 `@st.cache_data`와 `@st.cache_resource` 같은 캐시 전략도 함께 설계해야 합니다.[^6]

원하시면 이 구조를 기준으로 **SCM 대시보드용 실제 디렉터리 템플릿**과 **각 파일의 최소 코드 뼈대**까지 바로 만들어드릴게요.
<span style="display:none">[^10][^9]</span>

<div align="center">⁂</div>

[^1]: https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/file-organization

[^2]: https://medium.com/@prateek1994kumar2109/a-guide-for-building-a-multi-page-web-application-using-streamlit-5ffe3bbae645

[^3]: https://github.com/sanjeed5/awesome-cursor-rules-mdc/blob/main/rules-mdc/streamlit.mdc

[^4]: https://github.com/gabrieltempass/streamlit-navigation-bar/wiki/Multipage

[^5]: https://www.youtube.com/watch?v=YfFEFBulFrg

[^6]: https://discuss.streamlit.io/t/best-practices-for-building-genai-apps-with-streamlit/113364

[^7]: https://medium.com/@publiciscommerce/serving-models-using-streamlit-fastapi-a73af8da5ade

[^8]: https://about.gitlab.com/blog/how-we-built-a-structured-streamlit-application-framework-in-snowflake/

[^9]: https://www.mlwithramin.com/blog/streamlit-lab1

[^10]: https://github.com/saqiba123/shopify-app-using-fastapi-and-streamlit/blob/main/README.md

