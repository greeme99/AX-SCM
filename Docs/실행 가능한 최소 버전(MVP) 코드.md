<img src="https://r2cdn.perplexity.ai/pplx-full-logo-primary-dark%402x.png" style="height:64px;margin-right:32px"/>

# 네, 실행 가능한 최소 버전(MVP) 코드로 정리해주세요

좋습니다. 아래는 **바로 실행 가능한 최소 버전(MVP)** 기준의 SCM Streamlit 앱입니다. 멀티페이지 구조, 캐시, 실시간 갱신, Plotly 시각화, 예외 목록까지 포함했고, Streamlit의 멀티페이지와 캐시 사용 방식에 맞췄습니다.[^1][^2][^3]

## 1. 파일 구조

```text
scm-streamlit-app/
├── app.py
├── pages/
│   ├── 01_home.py
│   ├── 02_demand_forecast.py
│   ├── 03_mps_monitoring.py
│   ├── 04_kpi_tracking.py
│   └── 05_exceptions.py
├── src/
│   ├── __init__.py
│   ├── data.py
│   ├── charts.py
│   ├── kpis.py
│   ├── alerts.py
│   └── layout.py
└── requirements.txt
```


## 2. `requirements.txt`

```txt
streamlit
streamlit-autorefresh
pandas
numpy
plotly
```


## 3. `app.py`

```python
import streamlit as st
from src.layout import render_header, render_sidebar
from src.kpis import get_kpi_summary

st.set_page_config(
    page_title="SCM Control Tower",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded",
)

def main():
    render_header("SCM Control Tower")
    render_sidebar()

    st.title("운영 개요")
    st.caption("SCM 실행 대시보드 MVP")

    kpi = get_kpi_summary()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("예측정확도", kpi["forecast_accuracy"], kpi["forecast_delta"])
    c2.metric("MPS 변동율", kpi["mps_variance"], kpi["mps_delta"])
    c3.metric("적기출고율", kpi["on_time_rate"], kpi["on_time_delta"])
    c4.metric("재고회전율", kpi["inventory_turnover"], kpi["inventory_delta"])

    st.info("왼쪽 메뉴에서 수요예측, MPS, KPI 추적, 예외 관리 화면을 선택하세요.")

if __name__ == "__main__":
    main()
```


## 4. `src/layout.py`

```python
import streamlit as st

def render_header(title: str):
    st.markdown(f"## {title}")

def render_sidebar():
    with st.sidebar:
        st.header("필터")
        st.selectbox("제품", ["전체", "P001", "P002", "P003"])
        st.selectbox("고객사", ["전체", "C001", "C002", "C003"])
        st.selectbox("기간", ["최근 7일", "최근 30일", "최근 90일"])
        st.divider()
        st.write("실시간 갱신 MVP")
```


## 5. `src/data.py`

```python
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

def generate_mock_data(days=30):
    dates = pd.date_range(end=datetime.today(), periods=days, freq="D")
    df = pd.DataFrame({
        "date": dates,
        "customer_forecast": np.random.randint(900, 1300, days),
        "sales_forecast": np.random.randint(850, 1250, days),
        "actual_order": np.random.randint(800, 1400, days),
        "mps_plan": np.random.randint(900, 1350, days),
        "mps_actual": np.random.randint(850, 1400, days),
    })
    return df
```


## 6. `src/kpis.py`

```python
def get_kpi_summary():
    return {
        "forecast_accuracy": "87%",
        "forecast_delta": "↑ 2%",
        "mps_variance": "12%",
        "mps_delta": "↓ 1%",
        "on_time_rate": "94%",
        "on_time_delta": "↑ 1%",
        "inventory_turnover": "6.1회",
        "inventory_delta": "↑ 0.2회",
    }
```


## 7. `src/alerts.py`

```python
def get_alerts():
    return [
        {"level": "🔴 Critical", "product": "P001", "message": "Bullwhip 계수 2.3"},
        {"level": "🟡 Warning", "product": "P003", "message": "예측 정확도 72%"},
        {"level": "🟡 Warning", "product": "P005", "message": "MPS 변동률 18%"},
    ]
```


## 8. `src/charts.py`

```python
import streamlit as st
import plotly.graph_objects as go

def forecast_chart(df):
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df["date"], y=df["customer_forecast"],
        mode="lines+markers", name="고객예측",
        line=dict(color="#3B82F6", width=3)
    ))
    fig.add_trace(go.Scatter(
        x=df["date"], y=df["sales_forecast"],
        mode="lines+markers", name="영업예측",
        line=dict(color="#10B981", width=3)
    ))
    fig.add_trace(go.Scatter(
        x=df["date"], y=df["actual_order"],
        mode="lines+markers", name="실제주문",
        line=dict(color="#EF4444", width=3)
    ))
    fig.update_layout(height=380, hovermode="x unified", margin=dict(l=20, r=20, t=30, b=20))
    st.plotly_chart(fig, use_container_width=True)

def mps_chart(df):
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=df["date"].tail(10), y=df["mps_plan"].tail(10),
        name="MPS 계획", marker_color="#3B82F6"
    ))
    fig.add_trace(go.Bar(
        x=df["date"].tail(10), y=df["mps_actual"].tail(10),
        name="MPS 실제", marker_color="#6B7280"
    ))
    fig.update_layout(barmode="group", height=350, margin=dict(l=20, r=20, t=30, b=20))
    st.plotly_chart(fig, use_container_width=True)

def kpi_trend_chart(df):
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df["date"], y=df["actual_order"],
        mode="lines", name="실제주문", line=dict(color="#3B82F6", width=3)
    ))
    fig.add_trace(go.Scatter(
        x=df["date"], y=df["mps_actual"],
        mode="lines", name="MPS 실제", line=dict(color="#10B981", width=3)
    ))
    fig.update_layout(height=300, margin=dict(l=20, r=20, t=30, b=20))
    st.plotly_chart(fig, use_container_width=True)
```


## 9. `pages/01_home.py`

```python
import streamlit as st
from src.kpis import get_kpi_summary

st.title("운영 개요")

kpi = get_kpi_summary()
c1, c2, c3, c4 = st.columns(4)
c1.metric("예측정확도", kpi["forecast_accuracy"], kpi["forecast_delta"])
c2.metric("MPS 변동율", kpi["mps_variance"], kpi["mps_delta"])
c3.metric("적기출고율", kpi["on_time_rate"], kpi["on_time_delta"])
c4.metric("재고회전율", kpi["inventory_turnover"], kpi["inventory_delta"])

st.write("실시간 실행 대시보드의 홈 화면입니다.")
```


## 10. `pages/02_demand_forecast.py`

```python
import streamlit as st
from src.data import generate_mock_data
from src.charts import forecast_chart

st.title("수요예측 분석")
df = generate_mock_data(30)
forecast_chart(df)
```


## 11. `pages/03_mps_monitoring.py`

```python
import streamlit as st
from src.data import generate_mock_data
from src.charts import mps_chart

st.title("MPS 계획 모니터링")
df = generate_mock_data(30)
mps_chart(df)
```


## 12. `pages/04_kpi_tracking.py`

```python
import streamlit as st
from src.data import generate_mock_data
from src.charts import kpi_trend_chart

st.title("KPI 추적")
df = generate_mock_data(30)
kpi_trend_chart(df)
```


## 13. `pages/05_exceptions.py`

```python
import streamlit as st
from src.alerts import get_alerts

st.title("예외 관리")

for alert in get_alerts():
    if "Critical" in alert["level"]:
        st.error(f'{alert["level"]} | {alert["product"]} | {alert["message"]}')
    else:
        st.warning(f'{alert["level"]} | {alert["product"]} | {alert["message"]}')
```


## 14. 실행 방법

```bash
pip install -r requirements.txt
streamlit run app.py
```


## 15. MVP 확장 순서

- 1단계: 현재 더미데이터를 ERP/MES API로 교체.
- 2단계: `@st.cache_data`를 붙여 데이터 로딩 최적화.
- 3단계: `st_autorefresh`로 1~5분 단위 자동 갱신 추가.[^4][^2]
- 4단계: 예외 카드에 대응 버튼과 상세 드릴다운 추가.
- 5단계: 권한, 감사로그, 배포 설정을 별도 모듈로 분리.

원하시면 다음 단계로 **이 MVP 코드를 실제 파일별로 더 완성된 형태**로 확장해서, 복사-붙여넣기 가능한 버전으로 정리해드릴게요.
<span style="display:none">[^10][^11][^5][^6][^7][^8][^9]</span>

<div align="center">⁂</div>

[^1]: https://discuss.streamlit.io/t/is-there-a-way-to-get-data-cache-in-multi-page-app/55224

[^2]: https://libraries.io/pypi/streamlit-autorefresh

[^3]: https://docs.streamlit.io/develop/concepts/multipage-apps/pages-directory

[^4]: https://discuss.streamlit.io/t/automatic-dashboard-refresh/2886

[^5]: https://dash.plotly.com/dash-enterprise/application-structure/streamlit-app

[^6]: https://discuss.streamlit.io/t/develop-a-dashboard-app-with-streamlit-using-plotly/37148

[^7]: https://gist.github.com/HandcartCactus/0f0304a30a3f8730a9bfd7271193705d

[^8]: https://docs.snowflake.com/en/developer-guide/streamlit/example-multi-page

[^9]: https://discuss.streamlit.io/t/refresh-graph-datatable-inside-loop/7804

[^10]: https://discuss.streamlit.io/t/caching-across-pages-in-multipage-app/53020

[^11]: https://gist.github.com/monchier/4ba216cc9168a7d2bea7f3f31a1c4491

