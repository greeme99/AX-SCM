<img src="https://r2cdn.perplexity.ai/pplx-full-logo-primary-dark%402x.png" style="height:64px;margin-right:32px"/>

# Streamlit을 이용한 실시간 대시보드 UI 구현 코드 예시

아래는 **Streamlit + Plotly**로 만든 **실시간 SCM 대시보드 UI 구현 예시**입니다. `st.empty()`로 화면 슬롯을 미리 잡아두고, `streamlit-autorefresh`로 일정 간격마다 화면을 갱신하는 패턴이 가장 실무적입니다.[^1][^2][^3]

```python
import streamlit as st
from streamlit_autorefresh import st_autorefresh
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from datetime import datetime, timedelta

st.set_page_config(
    page_title="SCM Control Tower",
    layout="wide",
    initial_sidebar_state="expanded"
)

st_autorefresh(interval=5000, key="scm_refresh")  # 5초마다 새로고침 [web:66]

@st.cache_data(ttl=300)
def load_mock_data():
    dates = pd.date_range(end=datetime.today(), periods=30, freq="D")
    df = pd.DataFrame({
        "date": dates,
        "customer_forecast": np.random.randint(900, 1300, 30),
        "sales_forecast": np.random.randint(850, 1250, 30),
        "actual_order": np.random.randint(800, 1400, 30),
        "mps_plan": np.random.randint(900, 1350, 30),
        "mps_actual": np.random.randint(850, 1400, 30),
    })
    return df

df = load_mock_data()

df["forecast_accuracy"] = (
    1 - (df["sales_forecast"] - df["actual_order"]).abs() / df["actual_order"]
) * 100
df["mps_variance"] = (df["mps_actual"] - df["mps_plan"]) / df["mps_plan"] * 100

with st.sidebar:
    st.header("필터")
    product = st.selectbox("제품", ["P001", "P002", "P003", "P004"])
    customer = st.selectbox("고객사", ["C001", "C002", "C003"])
    period = st.selectbox("기간", ["최근 7일", "최근 30일", "최근 90일"])

st.title("SCM 실시간 실행 대시보드")

k1, k2, k3, k4 = st.columns(4)
with k1:
    st.metric("예측 정확도", f"{df['forecast_accuracy'].mean():.1f}%", "↑ 1.8%")
with k2:
    st.metric("MPS 변동율", f"{df['mps_variance'].abs().mean():.1f}%", "↓ 0.9%")
with k3:
    st.metric("적기 출고율", "94.2%", "↑ 0.7%")
with k4:
    st.metric("재고회전율", "6.1회", "↑ 0.2회")

c1, c2 = st.columns([2, 1])

with c1:
    st.subheader("수요예측 vs 실제 주문")
    fig1 = go.Figure()
    fig1.add_trace(go.Scatter(
        x=df["date"], y=df["customer_forecast"],
        mode="lines+markers", name="고객예측",
        line=dict(color="#3B82F6", width=3)
    ))
    fig1.add_trace(go.Scatter(
        x=df["date"], y=df["sales_forecast"],
        mode="lines+markers", name="영업예측",
        line=dict(color="#10B981", width=3)
    ))
    fig1.add_trace(go.Scatter(
        x=df["date"], y=df["actual_order"],
        mode="lines+markers", name="실제주문",
        line=dict(color="#EF4444", width=3)
    ))
    fig1.update_layout(
        height=380,
        hovermode="x unified",
        margin=dict(l=20, r=20, t=30, b=20),
        legend=dict(orientation="h")
    )
    st.plotly_chart(fig1, use_container_width=True)

with c2:
    st.subheader("예외 경보")
    alerts = [
        ("🔴", "P001", "Bullwhip 2.3"),
        ("🟡", "P003", "정확도 72%"),
        ("🟡", "P005", "MPS 변동 18%"),
        ("🔴", "P009", "재고부족 예상"),
    ]
    for icon, p, msg in alerts:
        st.warning(f"{icon} {p} - {msg}")

st.subheader("MPS 계획 vs 실제")
fig2 = go.Figure()
fig2.add_trace(go.Bar(
    x=df["date"].tail(10),
    y=df["mps_plan"].tail(10),
    name="MPS 계획",
    marker_color="#3B82F6"
))
fig2.add_trace(go.Bar(
    x=df["date"].tail(10),
    y=df["mps_actual"].tail(10),
    name="MPS 실제",
    marker_color="#6B7280"
))
fig2.update_layout(
    barmode="group",
    height=350,
    margin=dict(l=20, r=20, t=30, b=20),
    legend=dict(orientation="h")
)
st.plotly_chart(fig2, use_container_width=True)

st.subheader("MPS 변경 이력")
history = pd.DataFrame({
    "일자": df["date"].tail(5).dt.strftime("%Y-%m-%d"),
    "제품": ["P001", "P003", "P005", "P002", "P007"],
    "계획": [1000, 800, 1200, 900, 600],
    "실제": [1200, 650, 1250, 850, 620],
    "변경": ["+200", "-150", "+50", "-50", "+20"],
    "사유": ["수요증가", "예약취소", "자동조정", "생산지연", "안전재고"]
})
st.dataframe(history, use_container_width=True, hide_index=True)
```


## 구현 포인트

- `st_autorefresh()`는 **정기 갱신**에 적합합니다. 자동 새로고침이 필요하면 2~10초 단위로 조정하면 됩니다.[^2]
- `st.empty()`는 차트/테이블을 **같은 위치에서 계속 교체**할 때 유용합니다.[^4][^3]
- 실시간성이 더 중요하면, 데이터는 별도 API에서 받아오고 Streamlit은 **렌더링만 담당**하게 분리하는 편이 좋습니다.[^5][^6]
- `@st.cache_data(ttl=300)`로 5분 단위 캐시를 걸면 서버 부하를 줄이면서도 적당한 실시간성을 확보할 수 있습니다.[^3][^1]


## 실무 적용 팁

- 상단 KPI 4개는 경영진용 요약입니다.
- 가운데 선 그래프는 수요 변동 원인 파악용입니다.
- 우측 경보는 계획자·운영자 액션용입니다.
- 하단 MPS 테이블은 변경 이력 추적용입니다.
- 실제 운영에서는 `load_mock_data()` 자리에 ERP/MES/DB/API 연결 코드를 넣으면 됩니다.[^5][^3]

원하시면 다음 단계로 **“ERP API 연결형 버전”** 또는 **“실제 SCM KPI 구조에 맞춘 완성형 Streamlit 파일 구조”**로 이어서 정리해드릴 수 있습니다.
<span style="display:none">[^10][^7][^8][^9]</span>

<div align="center">⁂</div>

[^1]: https://discuss.streamlit.io/t/automatic-dashboard-refresh/2886

[^2]: https://github.com/kmcgrady/streamlit-autorefresh

[^3]: https://discuss.streamlit.io/t/how-to-build-a-real-time-live-dashboard-with-streamlit/24437/11

[^4]: https://discuss.streamlit.io/t/refresh-graph-datatable-inside-loop/7804

[^5]: https://medium.com/@ammusambanthar/real-time-dashboards-with-fastapi-and-streamlit-watchdog-and-streamlit-autorefresh-ce43dadc9664

[^6]: https://stackoverflow.com/questions/74550915/pulling-real-time-data-and-update-in-streamlit-and-asyncio

[^7]: https://towardsdatascience.com/creating-dynamic-dashboards-with-streamlit-747b98a68ab5/

[^8]: https://github.com/sandy1990418/streamlit-plotly/blob/master/README.md

[^9]: https://discuss.streamlit.io/t/develop-a-dashboard-app-with-streamlit-using-plotly/37148

[^10]: https://www.youtube.com/watch?v=YX4HCUWtMh8

