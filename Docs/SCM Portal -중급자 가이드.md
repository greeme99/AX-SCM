<img src="https://r2cdn.perplexity.ai/pplx-full-logo-primary-dark%402x.png" style="height:64px;margin-right:32px"/>

# 수요·공급계획 분석 웹앱 개발 절차 (중급자 가이드)

초보자 가이드의 단순화 단계를 건너뛰고, **생산성, 확장성, 유지보수성**을 고려한 중급 수준의 개발 절차를 제공합니다. 시스템 아키텍처 설계부터 CI/CD, 모델 최적화까지 포함합니다.

***

## 1 단계: 아키텍처 설계 및 기술 스택 선정 (1~2 일)

### 1.1 전체 시스템 아키텍처 설계

```
[데이터 소스] → [ETL 파이프라인] → [데이터 웨어하우스] → [AI 모델 레이어] → [API 레이어] → [프론트엔드] → [사용자]
     ↓                ↓                   ↓                    ↓                 ↓              ↓
  ERP/Excel      Python Scripts      PostgreSQL         Model Registry      FastAPI       React/Streamlit
  Google Sheets   (Airflow/Prefect)   (時系列 DB: Timescale)  (MLflow)        (REST/gRPC)   (대시보드)
```


### 1.2 기술 스택 선정 (중급 optimize)

| 레이어 | 추천 기술 | 선택 이유 | 대안 |
| :-- | :-- | :-- | :-- |
| **프론트엔드** | **Streamlit + Plotly** | Python-only, 대시보드 최적화, 10 분 내 프로토타입 | React + Recharts (더 복잡) |
| **백엔드 API** | **FastAPI** | 비동기 지원, 자동 Swagger docs, Python 네이티브 | Flask (경량), Django (무거움) |
| **데이터베이스** | **PostgreSQL + TimescaleDB** | 시계열 최적화, ACID 준수, 무료 | MySQL, MongoDB (NoSQL) |
| **ETL 오케스트레이션** | **Prefect** | 저코드, Pythonic, Airflow 보다 쉬움 | Airflow (복잡), Luigi |
| **AI 모델 학습** | **GluonTS + MLflow** | 시계열 특화, 모델 버전 관리 | Prophet + wandb |
| **모델 서빙** | **BentoML** | 모델 패킹, REST API 자동 생성 | TorchServe, TF Serving |
| **컨테이너** | **Docker** | 환경 일관성, 배포 간소화 | Podman |
| **오케스트레이션** | **Docker Compose** | 로컬 개발용, 단일 서버 | Kubernetes (과잉) |
| **補習監視** | **Grafana + Prometheus** | 실시간 모니터링, 알림 | Datadog (유료) |
| **CI/CD** | **GitHub Actions** | 무료, 통합 쉬움 | GitLab CI, Jenkins |

### 1.3 프로젝트 디렉토리 구조

```
scm-demand-forecasting/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI 엔트리포인트
│   ├── api/
│   │   ├── endpoints/
│   │   │   ├── forecast.py  # 예측 API
│   │   │   ├── kpi.py       # KPI API
│   │   │   └── data.py      # 데이터 업로드 API
│   │   └── dependencies.py  # DB 연결, 인증
│   ├── core/
│   │   ├── config.py        # 환경 변수 관리
│   │   └── security.py      # JWT 인증
│   ├── models/
│   │   ├── prophet_model.py # Prophet 학습/예측
│   │   ├── xgboost_model.py # XGBoost 학습/예측
│   │   └── mlflow_utils.py  # 모델 버전 관리
│   ├── schemas/
│   │   ├── forecast.py      # Pydantic 스키마
│   │   └── kpi.py           # KPI 응답 스키마
│   └── db/
│       ├── base.py          # SQLAlchemy base
│       ├── models.py        # DB 모델 정의
│       └── session.py       # DB 세션 관리
├── etl/
│   ├── extract.py           # 데이터 추출
│   ├── transform.py         # 데이터 전처리
│   └── load.py              # DB 로딩
├── workflows/
│   └── daily_forecast.py    # Prefect 워크플로
├── tests/
│   ├── test_api.py
│   └── test_models.py
├── docker/
│   ├── Dockerfile
│   └── docker-compose.yml
├── .env                     # 환경 변수
├── requirements.txt
├── pyproject.toml
└── README.md
```


***

## 2 단계: 데이터 인프라 구축 (2~3 일)

### 2.1 데이터베이스 설계 (ERD)

#### 핵심 테이블 7 개

**① products (제품 마스터)**

```
product_id (PK) | product_code | product_name | category | abc_class | lead_time | unit_cost
```

**② customers (고객사 마스터)**

```
customer_id (PK) | customer_code | customer_name | tier | industry | region
```

**③ demand_forecasts (수요예측 이력)**

```
forecast_id (PK) | product_id (FK) | customer_id (FK) | forecast_date | predicted_qty | forecast_type | created_by
```

- `forecast_type`: 'customer_purchase' | 'sales_department'

**④ actual_orders (실제 주문)**

```
order_id (PK) | product_id (FK) | customer_id (FK) | order_date | ordered_qty | delivered_qty | order_status
```

**⑤ mps_plans (MPS 계획)**

```
mps_id (PK) | product_id (FK) | plan_date | planned_qty | actual_qty | plan_status | change_reason | changed_at
```

**⑥ shipments (출고 이력)**

```
shipment_id (PK) | mps_id (FK) | scheduled_date | actual_date | qty | on_time_flag (BOOLEAN)
```

**⑦ kpi_metrics (KPI 집계)**

```
kpi_id (PK) | metric_date | product_id (FK) | forecast_accuracy | forecast_bias | mps_stability | on_time_delivery | inventory_turnover
```


### 2.2 TimescaleDB 확장 설정

PostgreSQL 에 시계열 최적화 추가:

```sql
-- TimescaleDB 확장 활성화
CREATE EXTENSION IF NOT EXISTS timescaledb;

-- demand_forecasts 를 하이پر테이블로 변환
SELECT create_hypertable('demand_forecasts', 'forecast_date');

-- 압축 설정 (1 개월 이상 데이터)
SELECT add_compress_job('demand_forecasts', interval '1 day');
```


### 2.3 ETL 파이프라인 (Prefect)

#### Prefect 워크플로 구조

```python
# workflows/daily_forecast.py

from prefect import flow, task
from etl.extract import extract_from_erp, extract_from_google_sheets
from etl.transform import transform_demand_data, calculate_kpi
from etl.load import load_to_postgres, sync_to_mlflow

@task
def extract_customer_forecast():
    """고객사 구매예측 추출"""
    return extract_from_google_sheets(sheet_id="xxx", range=" forecasts!A:Z")

@task
def extract_sales_forecast():
    """영업부서 수요예측 추출"""
    return extract_from_erp(table="sales_forecast", date_range="last_30_days")

@task
def transform_and_merge(customer_data, sales_data):
    """데이터 전처리 및 통합"""
    merged = transform_demand_data(customer_data, sales_data)
    return merged

@task
def compute_kpi(merged_data):
    """KPI 계산"""
    return calculate_kpi(merged_data)

@flow(name="daily-demand-forecast-pipeline")
def daily_forecast_flow():
    # 1. 데이터 추출
    customer_forecast = extract_customer_forecast()
    sales_forecast = extract_sales_forecast()
    
    # 2. 전처리 및 통합
    merged_data = transform_and_merge(customer_forecast, sales_forecast)
    
    # 3. DB 로딩
    load_to_postgres(merged_data, table="demand_forecasts")
    
    # 4. KPI 계산 및 저장
    kpi_metrics = compute_kpi(merged_data)
    load_to_postgres(kpi_metrics, table="kpi_metrics")
    
    # 5. 모델 재학습 (주 1 회)
    if is_monday():
        sync_to_mlflow(merged_data)
```


#### Prefect 오케스트레이션 설정

```yaml
# prefect.yaml
flows:
  - name: daily-demand-forecast-pipeline
    schedule: "0 6 * * *"  # 매일 06:00 실행
    retries: 3
    timeout: 3600
    notifications:
      - type: slack
        on: "FAILED"
        channels: ["#scm-alerts"]
```


***

## 3 단계: AI 모델 개발 및 최적화 (3~4 일)

### 3.1 하이브리드 예측 모델 아키텍처

```
                 ┌─────────────────────┐
                 │  입력FEATURES       │
                 │  - 과거 수요         │
                 │  - 고객예측         │
                 │  - 영업예측         │
                 │  - 계절성FEATURES   │
                 │  - 프로모션여부     │
                 └──────────┬──────────┘
                            │
           ┌────────────────┼────────────────┐
           │                │                │
           ▼                ▼                ▼
    ┌────────────┐  ┌────────────┐  ┌────────────┐
    │ Prophet    │  │ XGBoost    │  │ LSTM       │
    │ (기초예측) │  │ (비선형보정)│  │ (장기패턴) │
    └─────┬──────┘  └─────┬──────┘  └─────┬──────┘
          │               │               │
          └───────────────┼───────────────┘
                          ▼
                   ┌─────────────┐
                   │ Weighted    │
                   │ Ensemble    │
                   │ (출력통합)  │
                   └──────┬──────┘
                          ▼
                   ┌─────────────┐
                   │ 최종예측값  │
                   └─────────────┘
```


### 3.2 모델 학습 파이프라인 (MLflow 통합)

#### Feature Engineering

```python
# models/feature_engineering.py

def create_features(df, horizon=30):
    """
    시계열 특징 생성
    - 시차特徵 (lag features)
    - 이동평균
    - 계절성 더미
    - 외생변수
    """
    df = df.sort_values('date')
    
    # 시차特徵 (1, 7, 14, 30 일 전 수요)
    for lag in [1, 7, 14, 30]:
        df[f'demand_lag_{lag}'] = df['demand'].shift(lag)
    
    # 이동평균 (7 일, 30 일)
    df['demand_rolling_mean_7'] = df['demand'].rolling(7).mean()
    df['demand_rolling_mean_30'] = df['demand'].rolling(30).mean()
    
    # 계절성 더미
    df['day_of_week'] = df['date'].dt.dayofweek
    df['month'] = df['date'].dt.month
    df['is_month_end'] = df['date'].dt.is_month_end.astype(int)
    
    # 외생변수: 고객예측, 영업예측
    df['customer_forecast_diff'] = df['customer_forecast'] - df['customer_forecast'].shift(1)
    df['sales_forecast_diff'] = df['sales_forecast'] - df['sales_forecast'].shift(1)
    
    # 대상변수: 다음 날 수요
    df['target'] = df['demand'].shift(-1)
    
    return df.dropna()
```


#### 모델 학습 (MLflow 버전 관리)

```python
# models/train.py

import mlflow
import mlflow.sklearn
from prophet import Prophet
import xgboost as xgb

def train_hybrid_model(df, product_id):
    """
    하이브리드 모델 학습 및 MLflow 등록
    """
    with mlflow.start_run(run_name=f"product_{product_id}_hybrid"):
        
        # 1. Prophet 학습
        prophet_df = df.rename(columns={'date': 'ds', 'demand': 'y'})
        prophet_model = Prophet(
            yearly_seasonality=True,
            weekly_seasonality=True,
            holidays_us=True  # 한국 휴일 적용
        )
        prophet_model.fit(prophet_df)
        
        # Prophet 예측
        future = prophet_model.make_future_dataframe(periods=30)
        prophet_forecast = prophet_model.predict(future)
        
        # 2. XGBoost 학습 (Prophet 잔차 보정)
        df['prophet_pred'] = prophet_forecast['yhat'].values[:len(df)]
        df['residual'] = df['demand'] - df['prophet_pred']
        
        xgb_model = xgb.XGBRegressor(
            n_estimators=500,
            max_depth=6,
            learning_rate=0.05,
            subsample=0.8,
            colsample_bytree=0.8,
            random_state=42
        )
        
        feature_cols = [col for col in df.columns if col not in ['target', 'residual', 'prophet_pred']]
        xgb_model.fit(df[feature_cols], df['residual'])
        
        # 3. MLflow 로깅
        mlflow.log_param("prophet_seasonality", True)
        mlflow.log_param("xgb_n_estimators", 500)
        mlflow.log_metric("prophet_mae", calculate_mae(prophet_forecast, df))
        mlflow.log_metric("xgb_mae", calculate_mae(xgb_model, df[feature_cols], df['residual']))
        
        # 모델 등록
        mlflow.sklearn.log_model(xgb_model, "xgboost_residual_corrector")
        mlflow.prophet.log_model(prophet_model, "prophet_base")
        
        # 4. 하이브리드 예측 정확도
        hybrid_forecast = prophet_forecast['yhat'] + xgb_model.predict(df[feature_cols])
        hybrid_mae = calculate_mae(hybrid_forecast, df['demand'])
        mlflow.log_metric("hybrid_mae", hybrid_mae)
        
        return {
            'prophet_model': prophet_model,
            'xgb_model': xgb_model,
            'hybrid_mae': hybrid_mae
        }
```


### 3.3 모델 서빙 (BentoML)

```python
# models/serving.py

import bentoml
from bentoml.io import JSON

bentoml.sklearn.register_model("xgboost_residual_corrector", xgb_model)
bentoml.prophet.register_model("prophet_base", prophet_model)

@bentoml.service(
    name="scm-forecasting-service",
    resources={"cpu": "2", "memory": "4Gi"},
    traffic={"timeout": 60}
)
class ForecastingService:
    def __init__(self):
        self.prophet_model = bentoml.prophet.load("prophet_base")
        self.xgb_model = bentoml.sklearn.load("xgboost_residual_corrector")
    
    @bentoml.api(input=JSON, output=JSON)
    async def predict(self, features: dict):
        """
        실시간 예측 API
        입력: {"product_id": 123, "date": "2026-06-04", ...}
        출력: {"forecast_qty": 1250, "confidence_interval": [1100, 1400]}
        """
        prophet_input = self.format_prophet_input(features)
        prophet_pred = self.prophet_model.predict(prophet_input)
        
        xgb_input = self.format_xgb_input(features)
        residual_corrector = self.xgb_model.predict(xgb_input)
        
        final_prediction = prophet_pred + residual_corrector
        
        return {
            "forecast_qty": int(final_prediction),
            "confidence_interval": self.calculate_ci(final_prediction),
            "model_version": bentoml.get_model_version("hybrid_model")
        }
```


***

## 4 단계: API 레이어 개발 (2 일)

### 4.1 FastAPI 엔드포인트 설계

#### RESTful API 구조

```
GET    /api/v1/forecasts              # 예측 목록 조회
POST   /api/v1/forecasts/predict      # 실시간 예측
GET    /api/v1/forecasts/{product_id} # 제품별 예측 이력

GET    /api/v1/kpi/accuracy           # 예측 정확도
GET    /api/v1/kpi/bias               # 예측 편향
GET    /api/v1/kpi/mps-stability      # MPS 안정성

GET    /api/v1/data/demand            # 수요 데이터 조회
POST   /api/v1/data/upload            # 데이터 업로드

GET    /api/v1/health                 # 헬스체크
```


### 4.2 주요 API 구현

#### 예측 API

```python
# app/api/endpoints/forecast.py

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.prophet_model import HybridForecaster
from app.schemas.forecast import ForecastRequest, ForecastResponse

router = APIRouter(prefix="/forecasts", tags=["forecast"])

@router.post("/predict", response_model=ForecastResponse)
async def predict_demand(
    request: ForecastRequest,
    db: Session = Depends(get_db),
    forecaster: HybridForecaster = Depends(get_forecaster)
):
    """
    실시간 수요예측
    - 입력: 제품ID, 날짜, 외생변수
    - 출력: 예측수량, 신뢰구간, 예측확률
    """
    try:
        prediction = forecaster.predict(
            product_id=request.product_id,
            date=request.date,
            features=request.features
        )
        
        # DB 에 예측 이력 저장
        db_forecast = DemandForecast(
            product_id=request.product_id,
            forecast_date=request.date,
            predicted_qty=prediction['forecast_qty'],
            forecast_type="ai_model",
            created_by="system"
        )
        db.add(db_forecast)
        db.commit()
        
        return ForecastResponse(
            product_id=request.product_id,
            forecast_date=request.date,
            forecast_qty=prediction['forecast_qty'],
            confidence_interval=prediction['confidence_interval'],
            model_version=prediction['model_version']
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"예측 오류: {str(e)}")
```


#### KPI 계산 API

```python
# app/api/endpoints/kpi.py

from fastapi import APIRouter
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.kpi_utils import calculate_forecast_accuracy, calculate_mps_stability

router = APIRouter(prefix="/kpi", tags=["kpi"])

@router.get("/accuracy")
async def get_forecast_accuracy(
    product_id: int,
    start_date: str,
    end_date: str,
    db: Session = Depends(get_db)
):
    """
    예측 정확도 계산
    Accuracy = 100 × (1 - |예측 - 실제| / 실제)
    """
    forecasts = db.query(DemandForecast).filter(
        DemandForecast.product_id == product_id,
        DemandForecast.forecast_date.between(start_date, end_date)
    ).all()
    
    actuals = db.query(ActualOrders).filter(
        ActualOrders.product_id == product_id,
        ActualOrders.order_date.between(start_date, end_date)
    ).all()
    
    accuracy = calculate_forecast_accuracy(forecasts, actuals)
    
    return {
        "product_id": product_id,
        "period": f"{start_date} ~ {end_date}",
        "forecast_accuracy": round(accuracy, 2),
        "mae": calculate_mae(forecasts, actuals),
        "rmse": calculate_rmse(forecasts, actuals),
        "mape": calculate_mape(forecasts, actuals)
    }
```


***

## 5 단계: 프론트엔드 대시보드 개발 (3~4 일)

### 5.1 Streamlit 다중 페이지 구조

```
app.py
├── pages/
│   ├── 1_📊_대시보드-overview.py     # 메인 대시보드
│   ├── 2_📈_수요예측-analysis.py     # 수요예측 상세
│   ├── 3_📋_MPS_계획-monitor.py      # MPS 모니터링
│   ├── 4_📉_KPI_추적.py              # KPI 대시보드
│   └── 5_⚙️_설정.py                  # 시스템 설정
```


### 5.2 메인 대시보드 (와이어프레임)

```python
# pages/1_📊_대시보드-overview.py

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from app.api.client import ForecastAPI

st.set_page_config(
    page_title="SCM 수요·공급계획 대시보드",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("📊 SCM 수요·공급계획 분석 대시보드")

# 사이드바 필터
with st.sidebar:
    st.header("필터")
    product = st.selectbox("제품", get_products())
    customer = st.selectbox("고객사", get_customers())
    date_range = st.date_input("기간", value=(last_30_days, today))

# KPI 카드 (상단 4 칼럼)
col1, col2, col3, col4 = st.columns(4)

with col1:
    kpi_card("예측 정확도", f"{get_forecast_accuracy(product)}%", "↑ 2.3%", "success")

with col2:
    kpi_card("MPS 변동율", f"{get_mps_volatility(product)}%", "↓ 1.5%", "success")

with col3:
    kpi_card("적기 출고율", f"{get_on_time_delivery(product)}%", "↑ 0.8%", "success")

with col4:
    kpi_card("재고 회전율", f"{get_inventory_turnover(product)}회", "↑ 0.3회", "success")

# 중간: 수요예측 vs 실제 주문 그래프
st.subheader("📈 수요예측 vs 실제 주문")

fig = go.Figure()

fig.add_trace(go.Scatter(
    x=demand_data['date'],
    y=demand_data['predicted'],
    mode='lines',
    name='예측',
    line=dict(color='blue', width=3)
))

fig.add_trace(go.Scatter(
    x=demand_data['date'],
    y=demand_data['actual'],
    mode='lines',
    name='실제',
    line=dict(color='red', width=3, dash='dash')
))

fig.update_layout(
    height=400,
    hovermode='x unified',
    legend=dict(orientation="h", yanchor="bottom", y=1.02)
)

st.plotly_chart(fig, use_container_width=True)

# 하단: MPS 변동 이력 테이블
st.subheader("📋 최근 MPS 변동 이력")

mps_history = get_mps_history(product, limit=20)

st.dataframe(
    mps_history,
    use_container_width=True,
    hide_index=True,
    column_config={
        "plan_date": st.column_config.DateColumn("계획일"),
        "planned_qty": st.column_config.NumberColumn("계획수량", format="%d"),
        "change_reason": st.column_config.TextColumn("변경이유"),
    }
)

# 우측: 알림 패널
st.sidebar.subheader("🔔 알림")

alerts = get_recent_alerts(limit=5)
for alert in alerts:
    st.sidebar.warning(f"{alert['timestamp']}: {alert['message']}")
```


### 5.3 상호작용 기능 구현

#### 드릴다운 (Drill-down)

```python
# 제품 클릭 시 상세 페이지로 이동

if st.button("제품 상세 보기"):
    st.session_state['selected_product'] = product
    st.switch_page("pages/2_📈_수요예측_analysis.py")
```


#### 실시간 업데이트

```python
# 자동 새로고침 (60 초마다)

import time

if st.checkbox("자동 새로고침 활성화"):
    placeholder = st.empty()
    
    while True:
        with placeholder:
            render_dashboard()
        
        time.sleep(60)
```


***

## 6 단계: 컨테이너화 및 로컬 개발 환경 (1 일)

### 6.1 Dockerfile 다단계 빌드

```dockerfile
# Dockerfile

# 1 단계: 의존성 설치
FROM python:3.11-slim as builder

WORKDIR /app

RUN pip install --user --no-cache-dir \
    poetry==1.7.0

COPY pyproject.toml poetry.lock ./
RUN poetry export -f requirements.txt --output requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# 2 단계: 런타임 이미지
FROM python:3.11-slim as runtime

WORKDIR /app

# 시스템 의존성 추가
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

#-builder 에서 가상환경 복사
COPY --from=builder /root/.local /root/.local
ENV PATH=/root/.local/bin:$PATH

# 애플리케이션 코드 복사
COPY . .

# 환경 변수
ENV PYTHONPATH=/app
ENV PORT=8000

# 포트 노출
EXPOSE 8000

# 진입점
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
```


### 6.2 Docker Compose 설정

```yaml
# docker-compose.yml

version: '3.8'

services:
  # PostgreSQL + TimescaleDB
  db:
    image: timescale/timescaledb:latest-pg15
    environment:
      POSTGRES_DB: scm_db
      POSTGRES_USER: scm_user
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./init.sql:/docker-entrypoint-initdb.d/init.sql
    ports:
      - "5432:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U scm_user"]
      interval: 10s
      timeout: 5s
      retries: 5

  # FastAPI 백엔드
  api:
    build:
      context: .
      dockerfile: Dockerfile
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
    volumes:
      - .:/app
    environment:
      DATABASE_URL: postgresql://scm_user:${DB_PASSWORD}@db:5432/scm_db
      MLFLOW_TRACKING_URI: http://mlflow:5000
    ports:
      - "8000:8000"
    depends_on:
      db:
        condition: service_healthy

  # Streamlit 프론트엔드
  frontend:
    build:
      context: .
      dockerfile: Dockerfile.streamlit
    volumes:
      - .:/app
    environment:
      API_URL: http://api:8000
    ports:
      - "8501:8501"
    depends_on:
      - api

  # MLflow 모델 레지스트리
  mlflow:
    image: ghcr.io/mlflow/mlflow:v2.10.0
    command: mlflow server --host 0.0.0.0 --port 5000
    environment:
      MLFLOW_S3_ENDPOINT_URL: http://minio:9000
    ports:
      - "5000:5000"
    depends_on:
      - minio

  # MinIO (모델 저장소)
  minio:
    image: minio/minio:latest
    command: server /data
    environment:
      MINIO_ROOT_USER: minio_admin
      MINIO_ROOT_PASSWORD: minio_password
    volumes:
      - minio_data:/data
    ports:
      - "9000:9000"

  # Prefect 오케스트레이션
  prefect:
    image: prefecthq/prefect:2-latest
    command: prefect server start
    environment:
      PREFECT_API_DATABASE_CONNECTION_URL: postgresql://scm_user:${DB_PASSWORD}@db:5432/prefect_db
    ports:
      - "4200:4200"
    depends_on:
      - db

  # Grafana 모니터링
  grafana:
    image: grafana/grafana:10.0.0
    volumes:
      - grafana_data:/var/lib/grafana
      - ./grafana/provisioning:/etc/grafana/provisioning
    ports:
      - "3000:3000"
    environment:
      GF_SECURITY_ADMIN_PASSWORD: admin
    depends_on:
      - prometheus

  # Prometheus 메트릭 수집
  prometheus:
    image: prom/prometheus:v2.45.0
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml
      - prometheus_data:/prometheus
    ports:
      - "9090:9090"

volumes:
  postgres_data:
  minio_data:
  grafana_data:
  prometheus_data:
```


### 6.3 로컬 개발 시작

```bash
# 1. 모든 서비스 시작
docker-compose up -d

# 2. 서비스 상태 확인
docker-compose ps

# 3. 로그 확인
docker-compose logs -f api

# 4. 데이터베이스 접속
docker-compose exec db psql -U scm_user -d scm_db

# 5. API 테스트
curl http://localhost:8000/api/v1/health

# 6. 프론트엔드 접속
open http://localhost:8501

# 7. MLflow 대시보드
open http://localhost:5000

# 8. Grafana 모니터링
open http://localhost:3000
```


***

## 7 단계: CI/CD 파이프라인 구축 (1~2 일)

### 7.1 GitHub Actions 워크플로

```yaml
# .github/workflows/ci-cd.yml

name: CI/CD Pipeline

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  # 1. 테스트
  test:
    runs-on: ubuntu-latest
    
    services:
      postgres:
        image: timescale/timescaledb:latest-pg15
        env:
          POSTGRES_DB: test_db
          POSTGRES_USER: test_user
          POSTGRES_PASSWORD: test_password
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
        ports:
          - 5432:5432
    
    steps:
      - uses: actions/checkout@v3
      
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      
      - name: Install dependencies
        run: |
          pip install poetry
          poetry install
      
      - name: Run linting
        run: |
          poetry run flake8 app/
          poetry run black --check app/
      
      - name: Run unit tests
        run: |
          poetry run pytest tests/ -v --cov=app --cov-report=xml
      
      - name: Upload coverage
        uses: codecov/codecov-action@v3
        with:
          file: ./coverage.xml

  # 2. Docker 이미지 빌드
  build:
    needs: test
    runs-on: ubuntu-latest
    
    steps:
      - uses: actions/checkout@v3
      
      - name: Set up Docker Buildx
        uses: docker/setup-buildx-action@v2
      
      - name: Login to GitHub Container Registry
        uses: docker/login-action@v2
        with:
          registry: ghcr.io
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}
      
      - name: Build and push
        uses: docker/build-push-action@v4
        with:
          context: .
          push: true
          tags: ghcr.io/${{ github.repository }}/api:latest
          cache-from: type=gha
          cache-to: type=gha,mode=max

  # 3. 배포 (main 브랜치만)
  deploy:
    needs: build
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    
    steps:
      - uses: actions/checkout@v3
      
      - name: Deploy to production
        uses: appleboy/ssh-action@master
        with:
          host: ${{ secrets.PROD_HOST }}
          username: ${{ secrets.PROD_USER }}
          key: ${{ secrets.PROD_SSH_KEY }}
          script: |
            cd /opt/scm-forecasting
            docker-compose pull
            docker-compose up -d
            docker image prune -f
```


***

## 8 단계: 모니터링 및 로깅 (1 일)

### 8.1 Grafana 대시보드 구성

#### 주요 메트릭

| 메트릭 | 설명 | 경고 임계값 |
| :-- | :-- | :-- |
| `api_request_duration_seconds` | API 응답 시간 | > 500ms |
| `api_request_total{status="500"}` | 에러 요청 수 | > 1% |
| `forecast_accuracy` | 예측 정확도 | < 80% |
| `pipeline_execution_duration` | ETL 실행 시간 | > 30 분 |
| `db_connection_pool_ratio` | DB 연결 풀 비율 | > 90% |

### 8.2 로깅 구조

```python
# app/core/logging.py

import logging
from pythonjsonlogger import jsonlogger

def setup_logging():
    logger = logging.getLogger(__name__)
    
    # JSON 포맷터 (ELK 스택 호환)
    handler = logging.StreamHandler()
    formatter = jsonlogger.JsonFormatter(
        fmt='%(asctime)s %(name)s %(levelname)s %(message)s'
    )
    handler.setFormatter(formatter)
    
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    
    return logger

logger = setup_logging()

# 사용 예시
logger.info("예측 요청 처리", extra={
    "product_id": 123,
    "prediction_time_ms": 45,
    "model_version": "v2.3.1"
})
```


***

## 9 단계: 보안 및 인증 (1 일)

### 9.1 JWT 인증 구현

```python
# app/core/security.py

from datetime import datetime, timedelta
from jose import JWTError, jwt
from passlib.context import CryptContext

SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

async def get_current_user(token: str = Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=401,
        detail="인증 실패",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    
    return username
```


### 9.2 역할 기반 접근 제어 (RBAC)

```python
# app/api/dependencies.py

from enum import Enum

class UserRole(str, Enum):
    VIEWER = "viewer"      # 조회만 가능
    ANALYST = "analyst"    # 예측 실행 가능
    ADMIN = "admin"        # 모든 기능 사용

def require_role(required_role: UserRole):
    def role_checker(current_user: str = Depends(get_current_user)):
        user_role = get_user_role(current_user)
        
        role_hierarchy = {
            UserRole.VIEWER: 1,
            UserRole.ANALYST: 2,
            UserRole.ADMIN: 3
        }
        
        if role_hierarchy[user_role] < role_hierarchy[required_role]:
            raise HTTPException(
                status_code=403,
                detail="권한이 없습니다"
            )
        
        return current_user
    return role_checker

# 사용 예시
@router.post("/predict")
async def predict(
    user: str = Depends(require_role(UserRole.ANALYST))
):
    ...
```


***

## 10 단계: 테스트 및 품질 보증 (2 일)

### 10.1 테스트 전략

| 테스트 유형 | 도구 | 커버리지 목표 |
| :-- | :-- | :-- |
| **단위 테스트** | pytest | 80% 이상 |
| **통합 테스트** | pytest + TestContainer | API 엔드포인트 100% |
| **부하 테스트** | locust | 1000 RPS 처리 |
| **보안 테스트** | bandit, safety | 취약점 0 개 |

### 10.2 단위 테스트 예시

```python
# tests/test_forecast.py

import pytest
from app.models.prophet_model import HybridForecaster

def test_forecast_accuracy():
    """예측 정확도 테스트"""
    forecaster = HybridForecaster()
    
    # 테스트 데이터
    actual = [100, 120, 110, 130, 125]
    predicted = [105, 118, 112, 128, 130]
    
    accuracy = calculate_forecast_accuracy(actual, predicted)
    
    assert accuracy > 90, f"예측 정확도 {accuracy}%는 목표 90% 미만"
    assert accuracy <= 100

@pytest.mark.integration
def test_api_forecast_endpoint(test_client):
    """API 예측 엔드포인트 통합 테스트"""
    response = test_client.post(
        "/api/v1/forecasts/predict",
        json={
            "product_id": 123,
            "date": "2026-06-05",
            "features": {"customer_forecast": 150}
        }
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "forecast_qty" in data
    assert data["forecast_qty"] > 0
```


### 10.3 부하 테스트 (Locust)

```python
# tests/load_test.py

from locust import HttpUser, task, between

class ForecastUser(HttpUser):
    wait_time = between(1, 3)
    
    @task(3)
    def predict_demand(self):
        """예측 API 부하 테스트"""
        self.client.post("/api/v1/forecasts/predict", json={
            "product_id": 123,
            "date": "2026-06-05"
        })
    
    @task(1)
    def get_kpi(self):
        """KPI 조회 API 부하 테스트"""
        self.client.get("/api/v1/kpi/accuracy")
```


***

## 요약: 중급자 개발 일정 (2~3 주)

| 주차 | 주요 작업 | 산출물 |
| :-- | :-- | :-- |
| **1 주차** | 아키텍처 설계, DB 구축, ETL 파이프라인 | PostgreSQL, Prefect 워크플로 |
| **2 주차** | AI 모델 개발, API 레이어, 컨테이너화 | HybridModel, FastAPI, Docker |
| **3 주차** | 프론트엔드 대시보드, CI/CD, 모니터링 | Streamlit 앱, GitHub Actions, Grafana |
| **총계** |  | **40~50 시간 (주 20 시간 × 2~3 주)** |


***

## 중급자 핵심 체크리스트

- [ ] **아키텍처**: 마이크로서비스 준비, 확장 가능
- [ ] **데이터베이스**: TimescaleDB 시계열 최적화
- [ ] **AI 모델**: 하이브리드 (Prophet + XGBoost), MLflow 버전 관리
- [ ] **API**: RESTful, 자동 Swagger docs, 인증/인가
- [ ] **프론트엔드**: 다중 페이지, 상호작용, 필터링
- [ ] **DevOps**: Docker, CI/CD, 자동 테스트
- [ ] **모니터링**: Grafana 대시보드, 알림 설정
- [ ] **보안**: JWT 인증, RBAC, 환경 변수 관리
- [ ] **테스트**: 80% 이상 커버리지, 부하 테스트 통과

이 가이드를 따르면 **생산 환경 배포 가능한 수준**의 SCM 수요·공급계획 분석 웹앱을 구축할 수 있습니다.

