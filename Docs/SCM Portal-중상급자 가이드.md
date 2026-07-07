<img src="https://r2cdn.perplexity.ai/pplx-full-logo-primary-dark%402x.png" style="height:64px;margin-right:32px"/>

# 수요·공급계획 분석 웹앱 개발 절차 (중상급자 버전)

중상급자 관점에서 **엔터프라이즈급 확장성, 고가용성, 실시간 처리, MLOps, 도메인 특화 최적화**를 고려한 고급 개발 가이드를 제공합니다. 마이크로서비스 아키텍처, 이벤트 기반 설계, 실시간 스트리밍, 자동 스케일링 등을 포함합니다.

***

## 1 단계: 도메인 주도 설계 (DDD) 및 전략적 설계 (2~3 일)

### 1.1 도메인 분석 및 ubiquitous 언어 정의

#### 핵심 도메인 이벤트

```
OrderEvent:
  - OrderPlaced
  - OrderConfirmed
  - OrderCancelled
  - OrderPartiallyFulfilled

ForecastEvent:
  - ForecastCreated
  - ForecastUpdated
  - ForecastRevised (고객/영업 예측 변동)
  - ForecastAccuracyMeasured

ProductionEvent:
  - MPSPlanned
  - MPSChanged ⚠️ (핵심: 변동율 분석)
  - ProductionStarted
  - ProductionCompleted
  - ProductionDelayed

InventoryEvent:
  - StockReceived
  - StockReserved
  - StockShipped
  - StockOutOfBound ⚠️ (재고 이상 탐지)

SupplyChainEvent:
  - DemandPatternChanged ⚠️ (패턴 이상 탐지)
  - LeadTimeExtended
  - SupplierDelay
  - BullwhipEffectDetected ⚠️ (매우 중요)
```


### 1.2 바운디드 컨텍스트 정의

```
┌─────────────────────────────────────────────────────────────┐
│                    SCM CONTEXT MAP                          │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌──────────────────┐     ┌──────────────────┐             │
│  │  Demand          │────▶│  Supply          │             │
│  │  Forecasting     │     │  Planning        │             │
│  │  (Core Domain)   │     │  (Core Domain)   │             │
│  └────────┬─────────┘     └────────┬─────────┘             │
│           │                        │                        │
│           │  Upstream/Downstream   │                        │
│           ▼                        ▼                        │
│  ┌──────────────────┐     ┌──────────────────┐             │
│  │  Order           │     │  Production      │             │
│  │  Management      │     │  Execution       │             │
│  └──────────────────┘     └──────────────────┘             │
│           │                        │                        │
│           ▼                        ▼                        │
│  ┌──────────────────┐     ┌──────────────────┐             │
│  │  Inventory       │◀────│  Logistics       │             │
│  │  Management      │     │  (Shipping)      │             │
│  └──────────────────┘     └──────────────────┘             │
│                                                             │
│  ┌──────────────────────────────────────────┐              │
│  │  Analytics & Reporting (Supporting)      │              │
│  │  - KPI Dashboard                         │              │
│  │  - Forecast Accuracy Analysis            │              │
│  │  - Bullwhip Effect Detection             │              │
│  └──────────────────────────────────────────┘              │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```


### 1.3 애그리게이트 설계

#### DemandForecast 애그리게이트

```python
# demand_forecast/aggregate.py

from dataclasses import dataclass, field
from typing import List, Optional
from uuid import UUID, uuid4
from datetime import datetime

@dataclass
class ForecastRevision:
    revision_id: UUID
    revised_by: str  # 'customer' | 'sales' | 'ai_model'
    previous_qty: float
    new_qty: float
    revision_reason: str
    revised_at: datetime
    variance_rate: float  # (new - previous) / previous

@dataclass
class DemandForecast:
    forecast_id: UUID = field(default_factory=uuid4)
    product_id: UUID = None
    customer_id: UUID = None
    forecast_date: datetime = None
    base_forecast_qty: float = 0.0
    
    # 여러 예측 소스
    customer_forecast: Optional[float] = None
    sales_forecast: Optional[float] = None
    ai_forecast: Optional[float] = None
    consensus_forecast: Optional[float] = None  # 협상된 최종 예측
    
    # Revision history
    revisions: List[ForecastRevision] = field(default_factory=list)
    
    # KPI
    forecast_accuracy: Optional[float] = None
    forecast_bias: Optional[float] = None
    
    # Domain invariant
    def add_revision(self, revisor: str, new_qty: float, reason: str):
        if new_qty <= 0:
            raise ValueError("예측 수량은 0 보다 커야 함")
        
        revision = ForecastRevision(
            revision_id=uuid4(),
            revised_by=revisor,
            previous_qty=self.consensus_forecast or self.base_forecast_qty,
            new_qty=new_qty,
            revision_reason=reason,
            revised_at=datetime.utcnow(),
            variance_rate=(new_qty - (self.consensus_forecast or self.base_forecast_qty)) / 
                         (self.consensus_forecast or self.base_forecast_qty)
        )
        
        self.revisions.append(revision)
        self.consensus_forecast = new_qty
        
        # Domain event 발생
        return ForecastRevised(
            forecast_id=self.forecast_id,
            revision_id=revision.revision_id,
            variance_rate=revision.variance_rate
        )
    
    def calculate_accuracy(self, actual_qty: float) -> float:
        """예측 정확도 계산"""
        if actual_qty <= 0:
            raise ValueError("실제 수량은 0 보다 커야 함")
        
        accuracy = 100 * (1 - abs(self.consensus_forecast - actual_qty) / actual_qty)
        self.forecast_accuracy = accuracy
        return accuracy
    
    def validate(self):
        """도메인 인바리언트 검증"""
        if self.base_forecast_qty <= 0:
            raise ValueError("기본 예측 수량은 필수")
        if self.customer_forecast is None and self.sales_forecast is None:
            raise ValueError("최소 하나의 예측 소스 필요")
```


#### MPSPlan 애그리게이트

```python
# mps_planning/aggregate.py

@dataclass
class MPSPlan:
    mps_id: UUID = field(default_factory=uuid4)
    product_id: UUID = None
    plan_date: datetime = None
    planned_qty: float = 0.0
    actual_qty: float = 0.0
    
    # 계획 상태
    status: str = "planned"  # planned | changed | in_progress | completed | delayed
    
    # 변경 이력
    change_count: int = 0
    last_changed_at: Optional[datetime] = None
    
    # 적기 여부
    scheduled_shipment_date: datetime = None
    actual_shipment_date: Optional[datetime] = None
    
    def change_plan(self, new_qty: float, reason: str, changed_by: str):
        """MPS 계획 변경"""
        if new_qty <= 0:
            raise ValueError("생산 계획 수량은 양수여야 함")
        
        self.change_count += 1
        self.planned_qty = new_qty
        self.last_changed_at = datetime.utcnow()
        self.status = "changed"
        
        return MPSChanged(
            mps_id=self.mps_id,
            previous_qty=self.planned_qty,
            new_qty=new_qty,
            change_count=self.change_count
        )
    
    def mark_as_delayed(self, actual_date: datetime) -> bool:
        """지연 여부 판별"""
        self.actual_shipment_date = actual_date
        is_delayed = actual_date > self.scheduled_shipment_date
        
        if is_delayed:
            self.status = "delayed"
            return DelayedShipment(self.mps_id, actual_date, self.scheduled_shipment_date)
        
        self.status = "completed"
        return None
    
    @property
    def stability_score(self) -> float:
        """MPS 안정성 점수 (0~1)"""
        # 변경 횟수가 적을수록, 변경 폭이 작을수록 높음
        max_changes = 10  # 기준치
        return max(0, 1 - (self.change_count / max_changes))
```


### 1.4 도메인 서비스 design

```python
# demand_supply_services/sync_service.py

class DemandSupplySyncService:
    """
    수요 - 공급 동기화 서비스
    - 고객 예측 변동 → MPS 재계획 트리거
    - 수요 - 공급 불일치 탐지
    - Bullwhip 효과 감지
    """
    
    def __init__(
        self,
        forecast_repository: DemandForecastRepository,
        mps_repository: MPSPlanRepository,
        event_publisher: EventPublisher
    ):
        self.forecast_repo = forecast_repository
        self.mps_repo = mps_repository
        self.event_pub = event_publisher
    
    async def handle_forecast_revision(
        self,
        forecast_id: UUID,
        variance_rate: float
    ):
        """예측 변동 시 MPS 재계획 트리거"""
        
        # 1. 임계값 초과 확인 (예: ±20%)
        if abs(variance_rate) < 0.20:
            return  # 무시
        
        # 2. 관련 MPS 조회
        forecast = await self.forecast_repo.find_by_id(forecast_id)
        mps_plans = await self.mps_repo.find_by_product(
            forecast.product_id,
            date_range=forecast.forecast_date + timedelta(days=30)
        )
        
        # 3. MPS 재계획 필요성 판단
        for mps in mps_plans:
            required_adjustment = abs(variance_rate) * mps.planned_qty
            
            if required_adjustment > mps.planned_qty * 0.15:  # 15% 초과
                # MPS 변경 이벤트 발생
                event = MPSReplanRequired(
                    mps_id=mps.mps_id,
                    forecast_id=forecast_id,
                    variance_rate=variance_rate,
                    adjustment_qty=required_adjustment,
                    priority="high" if abs(variance_rate) > 0.30 else "medium"
                )
                
                await self.event_pub.publish(event)
        
        # 4. Bullwhip 효과 감지
        bullwhip_ratio = await self._calculate_bullwhip_effect(forecast.product_id)
        if bullwhip_ratio > 2.0:
            await self.event_pub.publish(BullwhipEffectDetected(
                product_id=forecast.product_id,
                bullwhip_ratio=bullwhip_ratio
            ))
    
    async def _calculate_bullwhip_effect(self, product_id: UUID) -> float:
        """
        Bullwhip 효과 계수 계산
        Bullwhip = Var(주문) / Var(수요)
        > 1: 공급사슬 상류로 변동성 증폭
        > 2: 심각한 Bullwhip 효과
        """
        demand_variance = await self._get_demand_variance(product_id)
        order_variance = await self._get_order_variance(product_id)
        
        return order_variance / demand_variance if demand_variance > 0 else 1.0
```


***

## 2 단계: 이벤트 기반 마이크로서비스 아키텍처 (3~4 일)

### 2.1 마이크로서비스 분할

```
┌─────────────────────────────────────────────────────────────────┐
│                    API GATEWAY (Kong/Traefik)                   │
└─────────────────────────────────────────────────────────────────┘
                              │
         ┌────────────────────┼────────────────────┐
         ▼                    ▼                    ▼
┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐
│  Demand         │  │  Supply         │  │  Analytics      │
│  Forecasting    │  │  Planning       │  │  Service        │
│  Service        │  │  Service        │  │                 │
│                 │  │                 │  │  - KPI 계산     │
│  - 예측 생성    │  │  - MPS 계획     │  │  - 리포트       │
│  - 예측 수정    │  │  - 재계획       │  │  - 대시보드     │
│  - 정확도 측정  │  │  - 적기 모니터링│  │                 │
└────────┬────────┘  └────────┬────────┘  └─────────────────┘
         │                    │
         ▼                    ▼
┌─────────────────────────────────────────────────────────┐
│              MESSAGE BROKER (Apache Kafka)              │
│                                                         │
│  Topics:                                                │
│  - forecast.revised        MPS.replan.required         │
│  - order.placed            production.delayed          │
│  - inventory.low           bullwhip.detected           │
└─────────────────────────────────────────────────────────┘
         │                    │                    │
         ▼                    ▼                    ▼
┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐
│  Order          │  │  Inventory      │  │  Notification   │
│  Service        │  │  Service        │  │  Service        │
└─────────────────┘  └─────────────────┘  └─────────────────┘
```


### 2.2 Kafka 아키텍처 설계

```yaml
# kafka-topics.yml

topics:
  # 수요 관련 이벤트
  - name: forecast.revised
    partitions: 12
    replication-factor: 3
    config:
      retention.ms: 604800000  # 7 일
      cleanup.policy: delete
  
  - name: order.placed
    partitions: 24
    replication-factor: 3
  
  - name: demand.pattern.changed
    partitions: 6
    replication-factor: 3
  
  # 공급 관련 이벤트
  - name: mps.replan.required
    partitions: 12
    replication-factor: 3
  
  - name: production.delayed
    partitions: 6
    replication-factor: 3
  
  - name: shipment.on.time.status
    partitions: 6
    replication-factor: 3
  
  # 이상 탐지
  - name: bullwhip.detected
    partitions: 3
    replication-factor: 3
  
  - name: inventory.out.of.bound
    partitions: 3
    replication-factor: 3

# Consumer Groups
consumer-groups:
  - name: mps-planning-consumer
    topics: [forecast.revised, order.placed]
    offset-reset: earliest
  
  - name: analytics-consumer
    topics: [forecast.revised, mps.replan.required, shipment.on.time.status]
    offset-reset: earliest
  
  - name: notification-consumer
    topics: [production.delayed, bullwhip.detected, inventory.out.of.bound]
    offset-reset: latest
```


### 2.3 마이크로서비스 구현 (FastAPI + Kafka)

#### Demand Forecasting Service

```python
# services/demand_forecasting/app/main.py

from fastapi import FastAPI
from kafka_consumer import ForecastConsumer
from kafka_producer import EventProducer
from domain.forecast_service import ForecastService

app = FastAPI(title="Demand Forecasting Service")

# 의존성 주입
forecast_service = ForecastService()
producer = EventProducer(bootstrap_servers=['kafka:9092'])
consumer = ForecastConsumer(group_id='forecast-service')

@app.on_event("startup")
async def startup():
    consumer.subscribe(['forecast.revised', 'order.placed'])
    
    # 비동기 컨슈머 시작
    asyncio.create_task(consumer.start())

@app.post("/forecasts")
async def create_forecast(forecast: ForecastCreate):
    """예측 생성"""
    result = await forecast_service.create_forecast(forecast)
    
    # 도메인 이벤트 발행
    await producer.send('forecast.created', {
        'forecast_id': str(result.forecast_id),
        'product_id': str(forecast.product_id),
        'qty': forecast.qty
    })
    
    return result

@consumer.on_message('forecast.revised')
async def handle_forecast_revised(message):
    """예측 변동 처리"""
    forecast_id = UUID(message['forecast_id'])
    variance_rate = message['variance_rate']
    
    # MPS 재계획 필요성 판단
    if abs(variance_rate) > 0.20:
        await producer.send('mps.replan.required', {
            'forecast_id': str(forecast_id),
            'variance_rate': variance_rate,
            'priority': 'high' if abs(variance_rate) > 0.30 else 'medium'
        })

@app.get("/forecasts/{forecast_id}/accuracy")
async def get_forecast_accuracy(forecast_id: UUID):
    """예측 정확도 계산"""
    accuracy = await forecast_service.calculate_accuracy(forecast_id)
    return {'forecast_id': str(forecast_id), 'accuracy': accuracy}
```


#### MPS Planning Service

```python
# services/mps_planning/app/main.py

from fastapi import FastAPI
from kafka_consumer import MPSConsumer
from domain.mps_service import MPSService

app = FastAPI(title="MPS Planning Service")

mps_service = MPSService()
consumer = MPSConsumer(group_id='mps-planning-consumer')

@app.on_event("startup")
async def startup():
    consumer.subscribe(['forecast.revised', 'order.placed'])
    asyncio.create_task(consumer.start())

@consumer.on_message('forecast.revised')
async def handle_replan_request(message):
    """MPS 재계획 처리"""
    forecast_id = UUID(message['forecast_id'])
    variance_rate = message['variance_rate']
    priority = message['priority']
    
    # 재계획 알고리즘 실행
    new_mps_plans = await mps_service.recalculate_mps(
        forecast_id=forecast_id,
        variance_rate=variance_rate
    )
    
    # MPS 변경 이벤트 발행
    for mps in new_mps_plans:
        await producer.send('mps.changed', {
            'mps_id': str(mps.mps_id),
            'previous_qty': mps.previous_qty,
            'new_qty': mps.new_qty,
            'change_count': mps.change_count
        })

@app.post("/mps/replan")
async def manual_replan(product_id: UUID, reason: str):
    """수동 MPS 재계획"""
    result = await mps_service.manual_replan(product_id, reason)
    return result
```


***

## 3 단계: 실시간 스트리밍 처리 (Kafka Streams / Flink) (3~4 일)

### 3.1 실시간 수요 패턴 탐지

```python
# streaming/demand_pattern_detector.py

from pyspark.sql import SparkSession
from pyspark.sql.functions import *
from pyspark.sql.window import Window

# Spark Streaming 세션 생성
spark = SparkSession.builder \
    .appName("DemandPatternDetector") \
    .config("spark.kafka.bootstrap.servers", "kafka:9092") \
    .getOrCreate()

# Kafka 소스読み込み
demand_stream = spark.readStream \
    .format("kafka") \
    .option("kafka.bootstrap.servers", "kafka:9092") \
    .option("subscribe", "order.placed,forecast.revised") \
    .option("startingOffsets", "latest") \
    .load()

# 파싱
parsed_stream = demand_stream.select(
    from_json(col("value").cast("string"), schema=DemandSchema).alias("data"),
    col("timestamp")
).select("data.*", "timestamp")

# 실시간 변동율 계산
windowed_variation = parsed_stream \
    .withWindow(window="10 minutes", slide="5 minutes") \
    .agg(
        avg("variation_rate").alias("avg_variation"),
        stdforum2("variation_rate").alias("std_variation"),
        count("*").alias("order_count")
    )

# 이상 탐지 (Z-score > 3)
anomaly_detection = windowed_variation \
    .withColumn("z_score", 
        (col("avg_variation") - mean("avg_variation").over(Window.orderBy())) 
        / stdforum2("avg_variation").over(Window.orderBy())
    ) \
    .filter(col("z_score") > 3)

# Kafka 싱크
query = anomaly_detection.writeStream \
    .format("kafka") \
    .option("kafka.bootstrap.servers", "kafka:9092") \
    .option("topic", "demand.pattern.changed") \
    .option("checkpointLocation", "/checkpoints/pattern-detector") \
    .start() \
    .awaitTermination()
```


### 3.2 실시간 Bullwhip 효과 감지

```python
# streaming/bullwhip_detector.py

from pyflink.datastream import StreamExecutionEnvironment
from pyflink.datastream.connectors.kafka import KafkaSource, KafkaSink
from pyflink.datastream.functions import ProcessFunction
from pyflink.common.typeinfo import BasicTypeInfo

class BullwhipDetector(ProcessFunction):
    """
    Bullwhip 효과 실시간 감지
    - 주문량 변동성 / 수요 변동성 계수 계산
    - 2.0 초과 시 경고
    """
    
    def process_element(self, value, ctx):
        product_id = value['product_id']
        quantity = value['quantity']
        timestamp = value['timestamp']
        
        # 제품별 변동성 계산 (滑动窗口 1 시간)
        demand_variance = self._calculate_variance(product_id, 'demand', quantity)
        order_variance = self._calculate_variance(product_id, 'order', quantity)
        
        bullwhip_ratio = order_variance / demand_variance if demand_variance > 0 else 1.0
        
        if bullwhip_ratio > 2.0:
            yield {
                'product_id': product_id,
                'bullwhip_ratio': bullwhip_ratio,
                'timestamp': timestamp,
                'severity': 'critical' if bullwhip_ratio > 3.0 else 'warning'
            }
    
    def _calculate_variance(self, product_id, stream_type, quantity):
        #滑动窗口 내 분산 계산 (구현 생략)
        pass

# Flink 파이프라인 설정
env = StreamExecutionEnvironment.get_execution_environment()

source = KafkaSource.builder() \
    .set_bootstrap_servers('kafka:9092') \
    .set_topics('order.placed', 'demand Actual') \
    .set_value_only_deserializer(JSONDeserializer()) \
    .build()

sink = KafkaSink.builder() \
    .set_bootstrap_servers('kafka:9092') \
    .set_record_serializer(JSONRecordSink('bullwhip.detected')) \
    .build()

stream = env.from_source(source, WatermarkStrategy.no_watermarks(), "Kafka Source")
stream.process(BullwhipDetector()).add_sink(sink)

env.execute("Bullwhip Detection Pipeline")
```


***

## 4 단계: 고급 AI/ML 파이프라인 (MLOps) (4~5 일)

### 4.1 실시간 모델 서빙 아키텍처

```
┌─────────────────────────────────────────────────────────────┐
│                   Model Serving Platform                    │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌──────────────────────────────────────────────────┐      │
│  │  Model Registry (MLflow)                         │      │
│  │  - v1.2.3 (Prophet + XGBoost)  ← Current         │      │
│  │  - v1.3.0 (LSTM + Transformer)  ← Staging        │      │
│  │  - v1.4.0 (Temporal Fusion)     ← Testing        │      │
│  └──────────────────────────────────────────────────┘      │
│                           │                                 │
│                           ▼                                 │
│  ┌──────────────────────────────────────────────────┐      │
│  │  Model Gateway (BentoML)                         │      │
│  │  - A/B 실험 관리                                  │      │
│  │  - Canary 배포                                    │      │
│  │  - 자동 롤백                                      │      │
│  └──────────────────────────────────────────────────┘      │
│                           │                                 │
│    ┌──────────────────────┼──────────────────────┐         │
│    ▼                      ▼                      ▼         │
│  ┌────────────┐     ┌────────────┐     ┌────────────┐     │
│  │  Prophet   │     │  XGBoost   │     │  LSTM      │     │
│  │  Service   │     │  Service   │     │  Service   │     │
│  │  (CPU)     │     │  (CPU)     │     │  (GPU)     │     │
│  └────────────┘     └────────────┘     └────────────┘     │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```


### 4.2 MLOps 파이프라인 (Kubeflow)

```yaml
# mlops/pipeline.yaml

apiVersion: kubeflow.org/v1beta1
kind: Pipeline
metadata:
  name: scm-forecasting-pipeline
spec:
  description: 수요예측 모델 학습 및 배포 파이프라인
  
  # 파라미터
  params:
    - name: product_id
      default: "all"
    - name: horizon
      default: "30"
    - name: model_type
      default: "hybrid"
  
  # 파이프라인 스텝
  steps:
    - name: data-extraction
      container:
        image: scm-forecasting/data-extraction:latest
        args:
          - --product-id={{{product_id}}}
          - --date-range=last_90_days
    
    - name: data-validation
      container:
        image: gson/tfx-validator:latest
        args:
          - --schema=schema.yaml
          - --data={{{data-extraction.output}}}
    
    - name: feature-engineering
      container:
        image: scm-forecasting/feature-engineering:latest
        args:
          - --input={{{data-validation.output}}}
          - --lag-features=1,7,14,30
          - --rolling-windows=7,30
    
    - name: model-training
      container:
        image: scm-forecasting/model-training:latest
        args:
          - --input={{{feature-engineering.output}}}
          - --model-type={{{model_type}}}
          - --horizon={{{horizon}}}
          - --hyperparam-search=true
      resources:
        limits:
          nvidia.com/gpu: 1
    
    - name: model-evaluation
      container:
        image: gson/tfx-evaluator:latest
        args:
          - --baseline-model=prod://latest
          - --candidate-model={{{model-training.output}}}
          - --metrics-threshold=MAE<100,Accuracy>85
    
    - name: model-registration
      container:
        image: mlflow/mlflow:latest
        args:
          - mlflow models register
          - --model-name=scm-forecasting
          - --run-id={{{model-training.run_id}}}
      
      # 조건부 분기
      condition:
        if: {{{model-evaluation.metrics.accuracy}}} > 85
      
    - name: canary-deployment
      container:
        image: scm-forecasting/deploy:latest
        args:
          - --model-version={{{model-registration.version}}}
          - --traffic-percent=10  # Canary 10%
```


### 4.3 A/B 테스트 및 캔러리 배포

```python
# mlops/model_gateway.py

from fastapi import FastAPI, Request
import random

app = FastAPI(title="Model Gateway")

class ModelGateway:
    def __init__(self):
        self.models = {
            'v1.2.3': {
                'endpoint': 'http://prophet-service:8000/predict',
                'traffic_percent': 90,  # 90% 트래픽
                'status': 'production'
            },
            'v1.3.0': {
                'endpoint': 'http://lstm-service:8000/predict',
                'traffic_percent': 10,  # 10% 트래픽 (Canary)
                'status': 'staging'
            }
        }
    
    async def route_request(self, request: Request) -> dict:
        """A/B 테스트 기반 라우팅"""
        
        # 사용자 ID 해시로 일관된 라우팅
        user_id = request.headers.get('user-id', str(random.randint(0, 1000)))
        user_hash = hash(user_id) % 100
        
        # 트래픽 분배
        for version, config in self.models.items():
            if user_hash < config['traffic_percent']:
                return await self.call_model(version, request)
        
        # 기본 모델 (최신 프로덕션)
        return await self.call_model('v1.2.3', request)
    
    async def call_model(self, version: str, request: Request) -> dict:
        """모델 호출"""
        model_config = self.models[version]
        
        start_time = time.time()
        response = await httpx.post(
            model_config['endpoint'],
            json=request.json()
        )
        latency = time.time() - start_time
        
        # 메트릭 로깅
        await self.log_metrics(
            model_version=version,
            latency=latency,
            status_code=response.status_code
        )
        
        return response.json()
    
    async def rollback(self, version: str):
        """자동 롤백"""
        if self.models[version]['status'] != 'production':
            return
        
        # 이전 프로덕션으로 롤백
        previous_version = self.get_previous_production_version()
        self.models[previous_version]['traffic_percent'] = 100
        self.models[version]['traffic_percent'] = 0
        
        await self.notify_team(f"Model {version} rolled back to {previous_version}")
```


### 4.4 모델 모니터링 및 이상 탐지

```python
# monitoring/model_monitor.py

from prometheus_client import Counter, Histogram, Gauge
import asyncio

# 메트릭 정의
PREDICTION_COUNT = Counter(
    'model_predictions_total',
    'Total predictions by model version',
    ['model_version', 'product_category']
)

PREDICTION_LATENCY = Histogram(
    'model_prediction_latency_seconds',
    'Prediction latency',
    ['model_version'],
    buckets=[0.01, 0.05, 0.1, 0.5, 1.0]
)

PREDICTION_DRIFT = Gauge(
    'model_prediction_drift',
    'Prediction distribution drift (PSI)',
    ['model_version']
)

ACCURACY_GAUGE = Gauge(
    'model_accuracy_percent',
    'Real-time forecast accuracy',
    ['model_version', 'product_id']
)

class ModelMonitor:
    def __init__(self):
        self.baseline_distributions = {}
        self.drift_threshold = 0.2  # PSI > 0.2 시 경고
    
    async def monitor_prediction(
        self,
        model_version: str,
        product_id: str,
        input_features: dict,
        prediction: float,
        actual: float = None
    ):
        """예측 메트릭 수집"""
        
        # 메트릭 로깅
        PREDICTION_COUNT.labels(
            model_version=model_version,
            product_category=self.get_category(product_id)
        ).inc()
        
        # 예측 분산 추적 (Concept Drift 감지)
        self._update_distribution(model_version, prediction)
        
        # 실제값이 있으면 정확도 계산
        if actual:
            accuracy = 100 * (1 - abs(prediction - actual) / actual)
            ACCURACY_GAUGE.labels(
                model_version=model_version,
                product_id=product_id
            ).set(accuracy)
            
            # 정확도 저하 감지
            if accuracy < 80:
                await self.alert_low_accuracy(model_version, product_id, accuracy)
    
    def _update_distribution(self, model_version: str, prediction: float):
        """예측 분산 추적 (PSI 계산)"""
        if model_version not in self.baseline_distributions:
            self.baseline_distributions[model_version] = []
        
        self.baseline_distributions[model_version].append(prediction)
        
        # 1000 개 샘플 유지 (슬라이딩 윈도우)
        if len(self.baseline_distributions[model_version]) > 1000:
            self.baseline_distributions[model_version].pop(0)
        
        # PSI 계산
        if len(self.baseline_distributions[model_version]) > 100:
            psi = self._calculate_psi(
                self.baseline_distributions[model_version]
            )
            PREDICTION_DRIFT.labels(model_version=model_version).set(psi)
            
            if psi > self.drift_threshold:
                await self.alert_drift(model_version, psi)
    
    async def alert_low_accuracy(self, model_version: str, product_id: str, accuracy: float):
        """정확도 저하 경고"""
        await slack.send({
            'text': f'🚨 Model Accuracy Low',
            'fields': {
                'Model Version': model_version,
                'Product ID': product_id,
                'Accuracy': f'{accuracy:.2f}%',
                'Threshold': '80%'
            }
        })
        
        # 자동 롤백 고려
        if accuracy < 70:
            await model_gateway.rollback(model_version)
```


***

## 5 단계: 고가용성 및 스케일링 (2~3 일)

### 5.1 Kubernetes 클러스터 설계

```yaml
# k8s/cluster-config.yaml

apiVersion: v1
kind: Namespace
metadata:
  name: scm-forecasting
  labels:
    name: scm-forecasting

---
# HorizontalPodAutoscaler -Demand Service
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: demand-forecasting-hpa
  namespace: scm-forecasting
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: demand-forecasting
  minReplicas: 3
  maxReplicas: 20
  metrics:
    - type: Resource
      resource:
        name: cpu
        target:
          type: Utilization
          averageUtilization: 70
    - type: Resource
      resource:
        name: memory
        target:
          type: Utilization
          averageUtilization: 80
    - type: Pods
      pods:
        metric:
          name: requests_per_second
        target:
          type: AverageValue
          averageValue: 1000

---
# PodDisruptionBudget - 고가용성
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata:
  name: demand-forecasting-pdb
  namespace: scm-forecasting
spec:
  minAvailable: 2
  selector:
    matchLabels:
      app: demand-forecasting

---
# NetworkPolicy - 보안
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: demand-forecasting-network
  namespace: scm-forecasting
spec:
  podSelector:
    matchLabels:
      app: demand-forecasting
  policyTypes:
    - Ingress
    - Egress
  ingress:
    - from:
        - namespaceSelector:
            matchLabels:
              name: gateway
      ports:
        - protocol: TCP
          port: 8000
  egress:
    - to:
        - namespaceSelector:
            matchLabels:
              name: kafka
      ports:
        - protocol: TCP
          port: 9092
```


### 5.2 서비스 메쉬 (Istio) 구성

```yaml
# k8s/istio-configuration.yaml

# Traffic Splitting - Canary 배포
apiVersion: networking.istio.io/v1beta1
kind: VirtualService
metadata:
  name: forecasting-service-vs
  namespace: scm-forecasting
spec:
  hosts:
    - forecasting-service
  http:
    - match:
        - headers:
            x-canary:
              exact: "true"
      route:
        - destination:
            host: forecasting-service
            subset: v1.3.0
          weight: 100
    - route:
        - destination:
            host: forecasting-service
            subset: v1.2.3
          weight: 90
        - destination:
            host: forecasting-service
            subset: v1.3.0
          weight: 10

---
# Circuit Breaker - 안정성
apiVersion: networking.istio.io/v1beta1
kind: DestinationRule
metadata:
  name: forecasting-service-dr
  namespace: scm-forecasting
spec:
  host: forecasting-service
  subsets:
    - name: v1.2.3
      labels:
        version: v1.2.3
    - name: v1.3.0
      labels:
        version: v1.3.0
  trafficPolicy:
    connectionPool:
      tcp:
        maxConnections: 100
      http:
        h2UpgradePolicy: UPGRADE
        http1MaxPendingRequests: 100
        http2MaxRequests: 1000
    outlierDetection:
      consecutive5xxErrors: 5
      interval: 30s
      baseEjectionTime: 30s
      maxEjectionPercent: 50

---
# Observability - 모니터링
apiVersion: networking.istio.io/v1beta1
kind: Telemetry
metadata:
  name: forecasting-telemetry
  namespace: scm-forecasting
spec:
  selector:
    matchLabels:
      app: forecasting-service
  metrics:
    - providers:
        - name: prometheus
      cardForемого:
        - REQUEST_COUNT
        - REQUEST_DURATION
        - REQUEST_BYTES
        - RESPONSE_BYTES
      tagging:
        - name: model_version
          key: model_version
        - name: product_category
          key: product_category
```


### 5.3 멀티 리전 배포 (재해 복구)

```yaml
# k8s/multi-region.yaml

#_primary region (Seoul)
apiVersion: v1
kind: ConfigMap
metadata:
  name: region-config
  namespace: scm-forecasting
data:
  region: "ap-northeast-2"
  primary: "true"

# Secondary region (Tokyo) - Warm standby
# Primary 장애 시 자동 페일오버
---
apiVersion: externaldns.k8s.io/v1alpha1
kind: DNSEndpoint
metadata:
  name: forecasting-dns
spec:
  endpoints:
    - dnsName: forecasting.scm.example.com
      targets:
        - primary-k8s.example.com  # Seoul
        - secondary-k8s.example.com  # Tokyo
      recordType: A
      routingPolicy:
        type: failover
        configuration:
          failover: PRIMARY
```


***

## 6 단계: 데이터 플랫폼 및 레이크하우스 (2~3 일)

### 6.1 Delta Lake 아키텍처

```
┌─────────────────────────────────────────────────────────────┐
│                    Data Lakehouse                           │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Raw Zone (Bronze)                                          │
│  ├── kafka/demand_forecast/                                 │
│  ├── kafka/order_events/                                    │
│  └── kafka/mps_plans/                                       │
│                                                             │
│  Curated Zone (Silver)                                      │
│  ├── cleaned/demand_forecasts/                              │
│  ├── cleaned/orders/                                        │
│  ├── cleaned/mps_plans/                                     │
│  └── enriched/forecast_vs_actual/                           │
│                                                             │
│  Serving Zone (Gold)                                        │
│  ├── aggregated/daily_kpi/                                  │
│  ├── aggregated/weekly_trends/                              │
│  ├── model_training_datasets/                               │
│  └── feature_store/                                         │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```


### 6.2 Delta Lake 테이블 정의

```python
# data_platform/delta_tables.py

from delta import DeltaTable
import pyspark.sql.functions as F

# Bronze: Raw 데이터
bronze_demand = spark.readStream \
    .format("kafka") \
    .option("kafka.bootstrap.servers", "kafka:9092") \
    .option("subscribe", "forecast.revised,order.placed") \
    .load() \
    .select(
        from_json(col("value").cast("string"), DemandSchema).alias("data"),
        col("timestamp"),
        col("topic"),
        col("partition")
    ) \
    .select("data.*", "timestamp", "topic", "partition")

# Silver: 정제된 데이터
silver_demand = bronze_demand \
    .filter(col("quantity").isNotNull() & (col("quantity") > 0)) \
    .withColumn("quantity_cleaned", 
        F.when(col("quantity") > 10000, col("quantity") * 0.9)  # 이상치 보정
        .otherwise(col("quantity"))
    ) \
    .withColumn("processing_time", current_timestamp())

# Gold: 집계 데이터 (feature store)
gold_features = silver_demand \
    .groupBy(
        col("product_id"),
        F.window(col("timestamp"), "1 day"),
        col("customer_id")
    ) \
    .agg(
        F.avg("quantity_cleaned").alias("avg_daily_demand"),
        F.stddev("quantity_cleaned").alias("demand_stddev"),
        F.count("*").alias("order_count"),
        F.max("quantity_cleaned").alias("max_demand"),
        F.min("quantity_cleaned").alias("min_demand")
    ) \
    .withColumn("cv", col("demand_stddev") / col("avg_demand"))  # 변동계수

# Delta Lake 테이블로 저장
silver_demand.writeStream \
    .format("delta") \
    .option("path", "/delta/demand_forecasts/silver") \
    .option("checkpointLocation", "/checkpoints/silver-demand") \
    .trigger(processingTime='5 minutes') \
    .start()

gold_features.writeStream \
    .format("delta") \
    .option("path", "/delta/feature_store/gold") \
    .option("checkpointLocation", "/checkpoints/gold-features") \
    .trigger(processingTime='1 hour') \
    .start()
```


### 6.3 Feature Store 구현

```python
# feature_store/feature_definitions.py

from feast import FeatureStore, FeatureView, Entity, ValueType
from feast.infra.offline_stores.contrib.spark_offline_store.spark_source import SparkSource
from datetime import timedelta

# Entity 정의
product = Entity(
    name="product_id",
    value_type=ValueType.STRING,
    description="Product ID"
)

customer = Entity(
    name="customer_id",
    value_type=ValueType.STRING,
    description="Customer ID"
)

# Feature View: Demand Features
demand_features = FeatureView(
    name="demand_features",
    entities=["product_id", "customer_id"],
    ttl=timedelta(days=30),
    features=[
        "avg_daily_demand:float",
        "demand_stddev:float",
        "demand_cv:float",
        "forecast_accuracy:float",
        "forecast_bias:float",
        "order_count:int",
        "max_demand:float",
        "min_demand:float",
        "trend_7d:float",
        "trend_30d:float"
    ],
    batch_source=SparkSource(
        name="silver_demand",
        path="/delta/demand_forecasts/silver"
    ),
    online_store=True
)

# Feature View: MPS Features
mps_features = FeatureView(
    name="mps_features",
    entities=["product_id"],
    ttl=timedelta(days=7),
    features=[
        "mps_change_count:int",
        "mps_stability_score:float",
        "avg_lead_time:float",
        "on_time_delivery_rate:float",
        "stockout_rate:float"
    ],
    batch_source=SparkSource(
        name="silver_mps",
        path="/delta/mps_plans/silver"
    )
)

# Feature Store 초기화
store = FeatureStore(repo_path="feature_store/")

# Online store 에서 Feature 어떻게
features = store.get_online_features(
    features=[
        "demand_features:avg_daily_demand",
        "demand_features:demand_cv",
        "demand_features:forecast_accuracy",
        "mps_features:mps_stability_score",
        "mps_features:on_time_delivery_rate"
    ],
    entity_rows=[
        {
            "product_id": "PROD-123",
            "customer_id": "CUST-456"
        }
    ]
).to_dict()
```


***

## 7 단계: 보안 및 컴플라이언스 (2 일)

### 7.1 Zero Trust 아키텍처

```yaml
# security/zero-trust.yaml

# mTLS 설정 (Istio)
apiVersion: security.istio.io/v1beta1
kind: PeerAuthentication
metadata:
  name: default
  namespace: scm-forecasting
spec:
  mtls:
    mode: STRICT  # 모든 서비스 간 통신 암호화

---
# RBAC (Role-Based Access Control)
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: forecasting-reader
  namespace: scm-forecasting
rules:
  - apiGroups: [""]
    resources: ["pods", "services"]
    verbs: ["get", "list", "watch"]
  - apiGroups: [""]
    resources: ["configmaps"]
    verbs: ["get"]

---
# RoleBinding
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: forecasting-reader-binding
  namespace: scm-forecasting
subjects:
  - kind: ServiceAccount
    name: forecasting-service-account
roleRef:
  kind: Role
  name: forecasting-reader
  apiGroup: rbac.authorization.k8s.io
```


### 7.2 데이터 암호화

```python
# security/data_encryption.py

from cryptography.fernet import Fernet
from sqlalchemy import Column, String, Integer
from sqlalchemy.ext.declarative import declarative_base
import os

Base = declarative_base()

class EncryptedString(String):
    """암호화된 문자열 컬럼"""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.cipher_suite = Fernet(os.getenv("ENCRYPTION_KEY").encode())
    
    def process_bind_param(self, value, dialect):
        """저장 시 암호화"""
        if value is None:
            return None
        return self.cipher_suite.encrypt(value.encode()).decode()
    
    def process_result_value(self, value, dialect):
        """조회 시 복호화"""
        if value is None:
            return None
        return self.cipher_suite.decrypt(value.encode()).decode()

class DemandForecast(Base):
    __tablename__ = 'demand_forecasts'
    
    forecast_id = Column(String, primary_key=True)
    product_id = Column(String, index=True)
    customer_id = Column(EncryptedString(255), index=True)  # 암호화
    forecast_qty = Column(Integer)
    customer_name = Column(EncryptedString(255))  # 암호화 (PII)
```


### 7.3 감사 로그 (Audit Logging)

```python
# security/audit_logger.py

from sqlalchemy import Column, String, DateTime, JSON
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime
import json

Base = declarative_base()

class AuditLog(Base):
    __tablename__ = 'audit_logs'
    
    id = Column(String, primary_key=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    user_id = Column(String, index=True)
    action = Column(String)  # CREATE, UPDATE, DELETE, READ
    resource_type = Column(String)  # forecast, mps, order
    resource_id = Column(String)
    old_value = Column(JSON)  # 변경 전 값
    new_value = Column(JSON)  # 변경 후 값
    ip_address = Column(String)
    user_agent = Column(String)

async def log_audit_event(
    user_id: str,
    action: str,
    resource_type: str,
    resource_id: str,
    old_value: dict = None,
    new_value: dict = None,
    request: Request = None
):
    """감사 로그 기록"""
    audit_log = AuditLog(
        id=str(uuid4()),
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        old_value=old_value,
        new_value=new_value,
        ip_address=request.client.host if request else None,
        user_agent=request.headers.get('user-agent') if request else None
    )
    
    db.add(audit_log)
    await db.commit()
```


***

## 8 단계: 성능 최적화 및 튜닝 (2~3 일)

### 8.1 데이터베이스 쿼리 최적화

```sql
-- 인덱스 최적화
CREATE INDEX idx_demand_product_date ON demand_forecasts(product_id, forecast_date DESC);
CREATE INDEX idx_mps_status_date ON mps_plans(status, plan_date DESC);
CREATE INDEX idx_orders_customer_product ON actual_orders(customer_id, product_id, order_date DESC);

-- 부분 인덱스 (변동만 추적)
CREATE INDEX idx_mps_changed ON mps_plans(product_id, changed_at DESC) 
WHERE change_count > 0;

-- 식 인덱스 (변동율 계산)
CREATE INDEX idx_forecast_variance ON demand_forecasts(product_id, 
    ((new_qty - previous_qty) / previous_qty)
) WHERE variance_rate > 0.20;

--CLUSTERED INDEX (시계열 데이터 순서 저장)
CLUSTER demand_forecasts USING idx_demand_product_date;

-- Materialized View (KPI 집계)
CREATE MATERIALIZED VIEW mv_daily_kpi AS
SELECT 
    product_id,
    DATE(forecast_date) as date,
    AVG(forecast_accuracy) as avg_accuracy,
    AVG(forecast_bias) as avg_bias,
    COUNT(*) as forecast_count
FROM demand_forecasts
GROUP BY product_id, DATE(forecast_date);

-- 자동 Refresh (매시간)
CREATE REFRESH MATERIALIZED VIEW CONCURRENTLY mv_daily_kpi
WITH (refresh_concurrently = true);
```


### 8.2 캐싱 전략 (Redis)

```python
# caching/redis_strategy.py

from redis import Redis
from functools import wraps
import json
import hashlib

redis_client = Redis(host='redis', port=6379, db=0)

def cache_result(ttl: int, prefix: str = ""):
    """캐시 디코레이터"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # 캐시 키 생성
            key_data = f"{prefix}:{func.__name__}:{args}:{kwargs}"
            cache_key = hashlib.sha256(key_data.encode()).hexdigest()
            
            # 캐시 조회
            cached = redis_client.get(cache_key)
            if cached:
                return json.loads(cached)
            
            # 실행
            result = await func(*args, **kwargs)
            
            # 캐시 저장
            redis_client.setex(
                cache_key,
                ttl,
                json.dumps(result, default=str)
            )
            
            return result
        return wrapper
    return decorator

# 사용 예시
@cache_result(ttl=3600, prefix="kpi")
async def get_forecast_accuracy(product_id: str, date_range: tuple):
    """예측 정확도 - 1 시간 캐시"""
    # DB 조회
    return await db.query(ForecastAccuracy).filter(...)

@cache_result(ttl=300, prefix="forecast")
async def get_realtime_forecast(product_id: str):
    """실시간 예측 - 5 분 캐시 (빈도 높음)"""
    return await model.predict(product_id)
```


### 8.3 비동기 처리 (AsyncIO)

```python
# asynchronous/workflow.py

import asyncio
import aiohttp

async def fetch_forecast_accuracy(product_id: str):
    """비동기 예측 정확도 조회"""
    async with aiohttp.ClientSession() as session:
        async with session.get(f'/api/kpi/accuracy?product_id={product_id}') as resp:
            return await resp.json()

async def fetch_mps_stability(product_id: str):
    """비동기 MPS 안정성 조회"""
    async with aiohttp.ClientSession() as session:
        async with session.get(f'/api/kpi/mps-stability?product_id={product_id}') as resp:
            return await resp.json()

async def fetch_all_kpi(product_id: str):
    """병렬 KPI 조회"""
    tasks = [
        fetch_forecast_accuracy(product_id),
        fetch_mps_stability(product_id),
        fetch_on_time_delivery(product_id),
        fetch_inventory_turnover(product_id)
    ]
    
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    return {
        'accuracy': results[0],
        'stability': results[1],
        'delivery': results[2],
        'turnover': results[3]
    }
```


***

## 9 단계: 관찰 가능성 (Observability) (2 일)

### 9.1 분산 추적 (Jaeger)

```python
# observability/tracing.py

from opentelemetry import trace
from opentelemetry.exporter.jaeger.thrift import JaegerExporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from fastapi import FastAPI

# Tracer 설정
trace.set_tracer_provider(TracerProvider())

tracer = trace.get_tracer(__name__)

# Jaeger exporter
jaeger_exporter = JaegerExporter(
    agent_host_name="jaeger",
    agent_port=6831
)

span_processor = BatchSpanProcessor(jaeger_exporter)
trace.get_tracer_provider().add_span_processor(span_processor)

# FastAPI 미들웨어
@app.middleware("http")
async def trace_requests(request: Request, call_next):
    with tracer.start_as_current_span(request.method) as span:
        span.set_attribute("http.method", request.method)
        span.set_attribute("http.url", str(request.url))
        
        response = await call_next(request)
        
        span.set_attribute("http.status_code", response.status_code)
        
        return response

# 사용자 정의 스팬
async def predict_demand(product_id: str):
    with tracer.start_as_current_span("predict_demand") as span:
        span.set_attribute("product_id", product_id)
        
        # Prophet 예측
        with tracer.start_as_current_span("prophet_prediction"):
            prophet_result = await prophet_model.predict(product_id)
        
        # XGBoost 보정
        with tracer.start_as_current_span("xgboost_correction"):
            xgb_result = await xgb_model.correct(prophet_result)
        
        return prophet_result + xgb_result
```


### 9.2 로깅 (ELK Stack)

```python
# observability/logging.py

import logging
from pythonjsonlogger import jsonlogger
import json

# JSON 포맷터 설정
logger = logging.getLogger(__name__)
handler = logging.StreamHandler()
formatter = jsonlogger.JsonFormatter(
    fmt='%(asctime)s %(name)s %(levelname)s %(message)s %(product_id)s %(model_version)s'
)
handler.setFormatter(formatter)
logger.addHandler(handler)
logger.setLevel(logging.INFO)

# 구조화된 로깅
def log_prediction(product_id: str, prediction: float, actual: float, model_version: str):
    logger.info("Prediction made", extra={
        "product_id": product_id,
        "prediction": prediction,
        "actual": actual,
        "model_version": model_version,
        "accuracy": 100 * (1 - abs(prediction - actual) / actual) if actual else None
    })
```


### 9.3 Grafana 대시보드

```json
{
  "dashboard": {
    "title": "SCM Demand Forecasting Dashboard",
    "panels": [
      {
        "title": "예측 정확도 (Real-time)",
        "type": "graph",
        "targets": [
          {
            "expr": "model_accuracy_percent{model_version=\"v1.2.3\"}",
            "legendFormat": "{{product_id}}"
          }
        ],
        "alert": {
          "conditions": [
            {
              "evaluator": {
                "params": [80],
                "type": "lt"
              },
              "operator": {
                "type": "and"
              },
              "query": {
                "params": ["A", "5m", "now"]
              },
              "reducer": {
                "params": [],
                "type": "avg"
              },
              "type": "query"
            }
          ],
          "executionErrorState": "alerting",
          "frequency": "1m",
          "handler": 1,
          "name": "예측 정확도 저하 경고",
          "noDataState": "no_data",
          "notifications": [
            {
              "uid": "slack-webhook"
            }
          ]
        }
      },
      {
        "title": "MPS 변동율 추이",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(mps_changes_total[1h])",
            "legendFormat": "{{product_id}}"
          }
        ]
      },
      {
        "title": "Bullwhip 효과 감지",
        "type": "singlestat",
        "targets": [
          {
            "expr": "bullwhip_ratio",
            "legendFormat": "{{product_id}}"
          }
        ],
        "alert": {
          "conditions": [
            {
              "evaluator": {
                "params": [2.0],
                "type": "gt"
              },
              "type": "query"
            }
          ]
        }
      }
    ]
  }
}
```


***

## 10 단계: 테스트 전략 (2~3 일)

### 10.1 계약 테스트 (Pact)

```python
# tests/contract_tests/forecast_consumer_test.py

from pact import Consumer, Provider
import pytest

pact = Consumer('MPSPlanningService').has_pact_with(Provider('DemandForecastingService'))
pact.start_service()

@pact.verify_pact
def test_forecast_accuracy_endpoint():
    """예측 정확도 API 계약 테스트"""
    (pact
     .given('Forecast accuracy data exists for product PROD-123')
     .upon_receiving('A request for forecast accuracy')
     .with_request(
         'GET',
         '/api/v1/kpi/accuracy?product_id=PROD-123',
         headers={'Authorization': 'Bearer test-token'}
     )
     .will_respond_with(
         200,
         headers={'Content-Type': 'application/json'},
         body={
             'product_id': 'PROD-123',
             'forecast_accuracy': Pact.matches_string('85.5'),
             'mae': Pact.matches_number(12.3),
             'period': Pact.matches_string('2026-05-01 ~ 2026-05-31')
         }
     )
    )
    
    with pact:
        response = requests.get(
            'http://demand-forecasting:8000/api/v1/kpi/accuracy?product_id=PROD-123',
            headers={'Authorization': 'Bearer test-token'}
        )
        
        assert response.status_code == 200
        assert response.json()['forecast_accuracy'] > 80
```


### 10.2 부하 테스트 (K6)

```javascript
// tests/load_test/forecast_load_test.js

import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate } from 'k6/metrics';

// 사용자 정의 메트릭
const errorRate = new Rate('errors');

export let options = {
  stages: [
    { duration: '2m', target: 500 },   // 2 분간 500 사용자
    { duration: '5m', target: 1000 },  // 5 분간 1000 사용자
    { duration: '5m', target: 1000 },  // 5 분간 유지
    { duration: '2m', target: 0 },     // 2 분간 감소
  ],
  thresholds: {
    http_req_duration: ['p(95)<500'],  // 95% 요청이 500ms 이내
    errors: ['rate<0.01'],             // 오류율 1% 미만
  }
};

export default function () {
  const url = 'http://forecasting:8000/api/v1/forecasts/predict';
  
  const payload = JSON.stringify({
    product_id: `PROD-${Math.floor(Math.random() * 1000)}`,
    date: '2026-06-05',
    features: {
      customer_forecast: Math.floor(Math.random() * 1000),
      sales_forecast: Math.floor(Math.random() * 1000)
    }
  });
  
  const headers = { 'Content-Type': 'application/json', 'Authorization': 'Bearer test-token' };
  
  const response = http.post(url, payload, headers);
  
  const checkResult = check(response, {
    'status is 200': (r) => r.status === 200,
    'response time < 500ms': (r) => r.timings.duration < 500,
    'has forecast_qty': (r) => JSON.parse(r.body).forecast_qty > 0,
  });
  
  errorRate.add(!checkResult);
  
  sleep(1);
}
```


***

## 요약: 중상급자 개발 일정 (4~6 주)

| 주차 | 주요 작업 | 산출물 |
| :-- | :-- | :-- |
| **1 주차** | DDD 설계, 바운디드 컨텍스트, 애그리게이트 | 도메인 모델, 이벤트 스키마 |
| **2 주차** | 마이크로서비스, Kafka 이벤트 기반 아키텍처 | 4 개 마이크로서비스, Kafka topics |
| **3 주차** | 실시간 스트리밍 (Flink/Spark), Bullwhip 탐지 | Stream processing 파이프라인 |
| **4 주차** | MLOps 파이프라인 (Kubeflow), A/B 테스트 | Model registry, Canary 배포 |
| **5 주차** | K8s 고가용성, Istio 서비스 메쉬, 멀티 리전 | Helm charts, HPA, PDB |
| **6 주차** | Delta Lake, Feature Store, Observability | Data lakehouse, Grafana 대시보드 |
| **총계** |  | **80~120 시간 (주 20 시간 × 4~6 주)** |


***

## 중상급자 핵심 체크리스트

- [ ] **DDD**: 도메인 이벤트, 바운디드 컨텍스트, 애그리게이트 명확히 정의
- [ ] **마이크로서비스**: 서비스 독립적 배포, Kafka 이벤트 기반 동기화
- [ ] **실시간 처리**: Flink/Spark Streaming, Bullwhip 효과 실시간 탐지
- [ ] **MLOps**: Kubeflow 파이프라인, MLflow 레지스트리, A/B 테스트, 자동 롤백
- [ ] **고가용성**: K8s HPA, PDB, 멀티 리전, 장애 조치 자동화
- [ ] **서비스 메쉬**: Istio mTLS, 트래픽 분배, 서킷 브레이커
- [ ] **데이터 플랫폼**: Delta Lake 레이크하우스, Feature Store
- [ ] **보안**: Zero Trust, mTLS, 암호화, 감사 로그, RBAC
- [ ] **관찰 가능성**: 분산 추적 (Jaeger), 구조화된 로깅 (ELK), Grafana 대시보드
- [ ] **테스트**: 계약 테스트 (Pact), 부하 테스트 (K6), 95% 이상 커버리지

이 가이드를 따르면 **엔터프라이즈급 생산 환경**에서 운영 가능한 고가용성, 확장성, 안정성을 갖춘 SCM 수요·공급계획 분석 플랫폼을 구축할 수 있습니다.

