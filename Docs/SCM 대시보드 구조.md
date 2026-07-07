<img src="https://r2cdn.perplexity.ai/pplx-full-logo-primary-dark%402x.png" style="height:64px;margin-right:32px"/>

# 네, SCM 대시보드 구조에 맞춰 파일 뼈대를 만들어주세요

좋습니다. 아래는 **SCM 대시보드용 Streamlit 파일 뼈대**입니다. Streamlit의 멀티페이지 구조와 운영용 분리 원칙에 맞춰 `app.py`를 진입점으로 두고, `pages/`, `src/components/`, `src/services/`, `src/data/`로 나눴습니다.[^1][^2]

## 프로젝트 구조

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
│   ├── __init__.py
│   ├── components/
│   │   ├── __init__.py
│   │   ├── kpi_card.py
│   │   ├── charts.py
│   │   ├── filters.py
│   │   └── alerts.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── api_client.py
│   │   ├── kpi_service.py
│   │   └── alert_service.py
│   ├── data/
│   │   ├── __init__.py
│   │   ├── loaders.py
│   │   ├── transforms.py
│   │   └── schemas.py
│   ├── layouts/
│   │   ├── __init__.py
│   │   ├── shell.py
│   │   └── sidebar.py
│   └── utils/
│       ├── __init__.py
│       ├── constants.py
│       ├── cache.py
│       └── helpers.py
├── assets/
│   ├── logo.png
│   └── styles.css
├── tests/
│   ├── test_kpi_service.py
│   ├── test_transforms.py
│   └── test_api_client.py
├── requirements.txt
└── README.md
```


## 핵심 파일 뼈대

### `app.py`

```python
import streamlit as st
from src.layouts.shell import render_shell
from src.layouts.sidebar import render_sidebar

st.set_page_config(
    page_title="SCM Control Tower",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded",
)

def main():
    render_shell()
    render_sidebar()

    st.title("SCM Control Tower")
    st.write("메인 홈 화면입니다.")

if __name__ == "__main__":
    main()
```


### `pages/01_home.py`

```python
import streamlit as st
from src.components.kpi_card import render_kpi_cards
from src.components.charts import render_forecast_chart
from src.services.kpi_service import get_kpi_summary

st.title("운영 개요")

kpi = get_kpi_summary()
render_kpi_cards(kpi)
render_forecast_chart()
```


### `pages/02_demand_forecast.py`

```python
import streamlit as st
from src.components.filters import render_common_filters
from src.components.charts import render_forecast_analysis

st.title("수요예측 분석")
render_common_filters()
render_forecast_analysis()
```


### `pages/03_mps_monitoring.py`

```python
import streamlit as st
from src.components.filters import render_common_filters
from src.components.charts import render_mps_chart
from src.services.kpi_service import get_mps_summary

st.title("MPS 계획 모니터링")
render_common_filters()
st.metric("MPS 변동율", get_mps_summary()["variance"])
render_mps_chart()
```


### `pages/04_kpi_tracking.py`

```python
import streamlit as st
from src.components.charts import render_kpi_trend_chart
from src.services.kpi_service import get_kpi_trend

st.title("KPI 추적")
render_kpi_trend_chart(get_kpi_trend())
```


### `pages/05_exceptions.py`

```python
import streamlit as st
from src.components.alerts import render_alert_list
from src.services.alert_service import get_alerts

st.title("예외 관리")
render_alert_list(get_alerts())
```


### `pages/99_admin.py`

```python
import streamlit as st

st.title("관리 설정")
st.write("사용자, 알림, 데이터소스 설정")
```


***

## 공통 컴포넌트 뼈대

### `src/components/kpi_card.py`

```python
import streamlit as st

def render_kpi_cards(kpi: dict):
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("예측정확도", kpi["forecast_accuracy"], kpi["forecast_delta"])
    c2.metric("MPS 변동율", kpi["mps_variance"], kpi["mps_delta"])
    c3.metric("적기출고율", kpi["on_time_rate"], kpi["on_time_delta"])
    c4.metric("재고회전율", kpi["inventory_turnover"], kpi["inventory_delta"])
```


### `src/components/charts.py`

```python
import streamlit as st
import plotly.graph_objects as go

def render_forecast_chart():
    fig = go.Figure()
    fig.update_layout(height=380, margin=dict(l=20, r=20, t=30, b=20))
    st.plotly_chart(fig, use_container_width=True)

def render_forecast_analysis():
    st.info("예측 정확도 분석 차트 자리")

def render_mps_chart():
    st.info("MPS 차트 자리")

def render_kpi_trend_chart(data):
    st.info("KPI 추이 차트 자리")
```


### `src/components/filters.py`

```python
import streamlit as st

def render_common_filters():
    c1, c2, c3 = st.columns(3)
    with c1:
        st.selectbox("제품", ["전체", "P001", "P002"])
    with c2:
        st.selectbox("고객사", ["전체", "C001", "C002"])
    with c3:
        st.selectbox("기간", ["최근 7일", "최근 30일", "최근 90일"])
```


### `src/components/alerts.py`

```python
import streamlit as st

def render_alert_list(alerts: list[dict]):
    for alert in alerts:
        st.warning(f'{alert["level"]} {alert["product"]} - {alert["message"]}')
```


***

## 서비스 뼈대

### `src/services/kpi_service.py`

```python
def get_kpi_summary():
    return {
        "forecast_accuracy": "87%",
        "forecast_delta": "↑ 2%",
        "mps_variance": "12%",
        "mps_delta": "↓ 1%",
        "on_time_rate": "94%",
        "on_time_delta": "↑ 1%",
        "inventory_turnover": "6회",
        "inventory_delta": "↑ 0.3회",
    }

def get_mps_summary():
    return {"variance": "12%"}
```


### `src/services/alert_service.py`

```python
def get_alerts():
    return [
        {"level": "🔴 Critical", "product": "P001", "message": "Bullwhip 계수 2.3"},
        {"level": "🟡 Warning", "product": "P003", "message": "예측 정확도 72%"},
    ]
```


### `src/services/api_client.py`

```python
import requests

class ApiClient:
    def __init__(self, base_url: str):
        self.base_url = base_url

    def get(self, path: str):
        return requests.get(f"{self.base_url}{path}", timeout=10).json()
```


***

## 데이터/유틸 뼈대

### `src/data/loaders.py`

```python
import pandas as pd

def load_forecast_data(path: str) -> pd.DataFrame:
    return pd.read_csv(path)
```


### `src/data/transforms.py`

```python
def calc_forecast_accuracy(pred, actual):
    return (1 - abs(pred - actual) / actual) * 100
```


### `src/utils/constants.py`

```python
APP_NAME = "SCM Control Tower"
PRIMARY_COLOR = "#3B82F6"
SUCCESS_COLOR = "#10B981"
WARNING_COLOR = "#F59E0B"
DANGER_COLOR = "#EF4444"
```


### `src/utils/cache.py`

```python
import streamlit as st

@st.cache_data(ttl=300)
def cached_load(func, *args, **kwargs):
    return func(*args, **kwargs)
```


***

## `.streamlit/config.toml`

```toml
[theme]
primaryColor = "#3B82F6"
backgroundColor = "#FFFFFF"
secondaryBackgroundColor = "#F9FAFB"
textColor = "#111827"
font = "sans serif"
```


***

## `requirements.txt`

```txt
streamlit
pandas
numpy
plotly
requests
streamlit-autorefresh
```


***

## 운영 포인트

- `pages/`는 화면 단위, `src/`는 재사용 로직 단위로 나누는 것이 좋습니다.[^2][^1]
- 공통 위젯은 `components/`, 외부 연동은 `services/`로 분리하면 유지보수성이 올라갑니다.[^3][^4]
- 각 폴더에 `__init__.py`를 두면 패키지 import가 안정적입니다.[^5]
- 실제 운영에서는 `app.py`를 얇게 유지하고, 대부분의 로직은 `src/` 아래로 내려 보내는 방식이 좋습니다.[^6][^2]

원하시면 다음으로 바로 **“각 파일에 들어갈 실제 코드 초안”**을 더 채워서, 실행 가능한 최소 버전(MVP) 형태로 정리해드릴게요.
<span style="display:none">[^10][^7][^8][^9]</span>

<div align="center">⁂</div>

[^1]: https://docs.streamlit.io/develop/concepts/multipage-apps/pages-directory

[^2]: https://docs.streamlit.io/get-started/fundamentals/additional-features

[^3]: https://github.com/mcandemir/streamlit-project-template

[^4]: https://github.com/cedanl/streamlit-app-template

[^5]: https://discuss.streamlit.io/t/multipage-app-directory-structure-and-imports/61344

[^6]: https://discuss.streamlit.io/t/streamlit-project-folder-structure-for-medium-sized-apps/5272

[^7]: https://discuss.streamlit.io/t/question-about-project-structure/28867

[^8]: https://github.com/streamlit/component-template

[^9]: https://docs.streamlit.io/develop/api-reference/layout

[^10]: https://docs.streamlit.io/get-started/tutorials/create-a-multipage-app

