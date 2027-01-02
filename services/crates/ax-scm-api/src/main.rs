// AX-SCM Rust Axum HTTP API 진입점: SCM 운영 조회, S&OP 승인 릴레이, MDM 동기화, Playbook 진행 상태를 제공한다.
use axum::{
    extract::{Path, State},
    http::{HeaderMap, HeaderValue, Method},
    routing::{get, post},
    Json, Router,
};
use chrono::{DateTime, Utc};
use scm_core::{
    overview::{get_alerts, get_kpis, get_overview, get_view, build_development_records},
    verify_internal_secret, AppError,
};
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use sqlx::{postgres::PgPoolOptions, PgPool, Row};
use std::{collections::HashMap, net::SocketAddr, sync::Arc, time::Duration};
use tower_http::cors::{Any, CorsLayer};
use tracing::{info, warn};
use uuid::Uuid;

#[derive(Clone)]
struct AppState {
    pool: PgPool,
    http: reqwest::Client,
    internal_secret: String,
    ppmrp_sop_url: String,
    erp_sop_url: Option<String>,
}

#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
struct MdmItemRef {
    item_id: Uuid,
    item_code: String,
    item_name: String,
    item_type: String,
    base_uom: String,
    status: String,
    company_code: String,
    source_updated_at: String,
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
struct ApproveSopBody {
    sop_id: Option<String>,
    cycle: String,
    approved_by: String,
    items: Option<Vec<Value>>,
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
struct PlaybookPutBody {
    cases: Option<HashMap<String, Value>>,
    case_id: Option<String>,
    done: Option<bool>,
    note: Option<String>,
}

#[tokio::main]
async fn main() {
    tracing_subscriber::fmt()
        .with_env_filter(std::env::var("RUST_LOG").unwrap_or_else(|_| "info".into()))
        .init();

    let db_url = std::env::var("DATABASE_URL")
        .unwrap_or_else(|_| "postgresql://greeme:greeme@127.0.0.1:15432/axedp".to_string());
    let pool = PgPoolOptions::new()
        .max_connections(10)
        .connect(&db_url)
        .await
        .expect("PostgreSQL 연결 실패");

    sqlx::query(
        "CREATE TABLE IF NOT EXISTS scm.playbook_progress (
            case_id TEXT PRIMARY KEY,
            done BOOLEAN NOT NULL DEFAULT false,
            note TEXT NOT NULL DEFAULT '',
            updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
        )",
    )
    .execute(&pool)
    .await
    .expect("scm.playbook_progress 테이블 생성 실패");

    let state = Arc::new(AppState {
        pool,
        http: reqwest::Client::builder()
            .timeout(Duration::from_secs(8))
            .build()
            .expect("HTTP 클라이언트 초기화 실패"),
        internal_secret: std::env::var("INTERNAL_EVENT_SECRET").unwrap_or_default().trim().to_string(),
        ppmrp_sop_url: std::env::var("PPMRP_SOP_EVENT_URL")
            .unwrap_or_else(|_| "http://127.0.0.1:3006/api/internal/events/scm-sop-approved".to_string()),
        erp_sop_url: std::env::var("ERP_SOP_EVENT_URL")
            .ok()
            .map(|s| s.trim().to_string())
            .filter(|s| !s.is_empty()),
    });

    let origin = std::env::var("SCM_WEB_ORIGIN").unwrap_or_else(|_| "http://localhost:3009".to_string());
    let cors = if origin == "*" {
        CorsLayer::new().allow_origin(Any).allow_methods(Any).allow_headers(Any)
    } else {
        let mut origins: Vec<HeaderValue> = vec![
            HeaderValue::from_str(&origin).unwrap_or_else(|_| HeaderValue::from_static("http://localhost:3009")),
            HeaderValue::from_static("http://127.0.0.1:3009"),
            HeaderValue::from_static("http://localhost:3010"),
        ];
        origins.dedup();
        CorsLayer::new()
            .allow_origin(origins)
            .allow_methods([Method::GET, Method::POST, Method::PUT, Method::PATCH, Method::OPTIONS])
            .allow_headers(Any)
    };

    let api_v1 = Router::new()
        .route("/health", get(health_ready))
        .route("/health/ready", get(health_ready))
        .route("/scm/overview", get(scm_overview))
        .route("/scm/kpis", get(scm_kpis))
        .route("/scm/alerts", get(scm_alerts))
        .route("/scm/views/:view", get(scm_view))
        .route("/scm/playbook-progress", get(get_playbook).put(save_playbook).patch(save_playbook))
        .route("/sop/approve", post(approve_sop))
        .route("/internal/events/mdm-items", get(list_mdm_items))
        .route("/internal/events/mdm-partners", get(list_mdm_partners))
        .route("/internal/events/mdm-item-upserted", post(on_item_upserted))
        .route("/internal/events/mdm-item-deactivated", post(on_item_deactivated))
        .route("/internal/events/mdm-partner-upserted", post(on_partner_upserted));

    let app = Router::new()
        .nest("/api/v1", api_v1)
        .layer(cors)
        .with_state(state);

    let port: u16 = std::env::var("SCM_API_PORT")
        .or_else(|_| std::env::var("PORT"))
        .ok()
        .and_then(|s| s.parse().ok())
        .unwrap_or(4090);
    let addr = SocketAddr::from(([0, 0, 0, 0], port));
    info!("ax-scm-api listening on {}", addr);
    let listener = tokio::net::TcpListener::bind(addr).await.expect("포트 바인딩 실패");
    axum::serve(listener, app).await.expect("서버 실행 실패");
}

async fn health_ready() -> Json<Value> {
    Json(json!({ "status": "ready", "service": "ax-scm-api" }))
}

async fn scm_overview() -> Json<Value> {
    Json(json!(get_overview()))
}

async fn scm_kpis() -> Json<Value> {
    let records = build_development_records();
    Json(json!(get_kpis(&records)))
}

async fn scm_alerts() -> Json<Value> {
    let records = build_development_records();
    Json(json!(get_alerts(&records)))
}

async fn scm_view(Path(view): Path<String>) -> Result<Json<Value>, AppError> {
    let model = get_view(&view).ok_or_else(|| AppError::not_found(format!("알 수 없는 SCM 뷰입니다: {view}")))?;
    Ok(Json(json!(model)))
}

async fn get_playbook(State(state): State<Arc<AppState>>) -> Result<Json<Value>, AppError> {
    let rows = sqlx::query("SELECT case_id, done, note FROM scm.playbook_progress ORDER BY case_id ASC")
        .fetch_all(&state.pool)
        .await
        .map_err(|e| AppError::internal(format!("DB 조회 오류: {e}")))?;

    let mut cases = serde_json::Map::new();
    for r in rows {
        let id: String = r.get("case_id");
        let done: bool = r.get("done");
        let note: String = r.get("note");
        if let Ok(parsed) = serde_json::from_str::<Value>(&note) {
            if parsed.is_array() || parsed.is_object() {
                cases.insert(id, parsed);
                continue;
            }
        }
        cases.insert(id, json!({ "done": done, "note": note }));
    }
    Ok(Json(json!({ "ok": true, "cases": cases })))
}

async fn save_playbook(
    State(state): State<Arc<AppState>>,
    Json(body): Json<PlaybookPutBody>,
) -> Result<Json<Value>, AppError> {
    let mut tx = state.pool.begin().await.map_err(|e| AppError::internal(format!("트랜잭션 오류: {e}")))?;
    if let Some(cases) = body.cases {
        for (id, val) in cases {
            let (done, note) = if val.is_array() {
                (val.as_array().map(|a| !a.is_empty()).unwrap_or(false), val.to_string())
            } else {
                (
                    val.get("done").and_then(|v| v.as_bool()).unwrap_or(false),
                    val.get("note").and_then(|v| v.as_str()).map(|s| s.to_string()).unwrap_or_else(|| val.to_string()),
                )
            };
            sqlx::query(
                "INSERT INTO scm.playbook_progress (case_id, done, note, updated_at)
                 VALUES ($1, $2, $3, now())
                 ON CONFLICT (case_id) DO UPDATE SET
                   done = EXCLUDED.done,
                   note = EXCLUDED.note,
                   updated_at = now()",
            )
            .bind(id)
            .bind(done)
            .bind(note)
            .execute(&mut *tx)
            .await
            .map_err(|e| AppError::internal(format!("저장 오류: {e}")))?;
        }
    } else if let Some(case_id) = body.case_id {
        sqlx::query(
            "INSERT INTO scm.playbook_progress (case_id, done, note, updated_at)
             VALUES ($1, $2, $3, now())
             ON CONFLICT (case_id) DO UPDATE SET
               done = EXCLUDED.done,
               note = EXCLUDED.note,
               updated_at = now()",
        )
        .bind(case_id)
        .bind(body.done.unwrap_or(false))
        .bind(body.note.unwrap_or_default())
        .execute(&mut *tx)
        .await
        .map_err(|e| AppError::internal(format!("저장 오류: {e}")))?;
    }
    tx.commit().await.map_err(|e| AppError::internal(format!("커밋 오류: {e}")))?;
    get_playbook(State(state)).await
}

async fn approve_sop(
    State(state): State<Arc<AppState>>,
    Json(body): Json<ApproveSopBody>,
) -> Result<Json<Value>, AppError> {
    if body.cycle.trim().is_empty() || body.approved_by.trim().is_empty() {
        return Err(AppError::bad_request("cycle과 approvedBy는 필수입니다."));
    }
    let now = Utc::now().to_rfc3339();
    let sop_id = body.sop_id.unwrap_or_else(|| Uuid::new_v4().to_string());
    let event_id = Uuid::new_v4().to_string();
    let event = json!({
        "specversion": "1.0",
        "id": event_id,
        "source": "/domains/scm",
        "type": "com.ax.scm.sop.approved.v1",
        "time": now,
        "datacontenttype": "application/json",
        "subject": sop_id,
        "data": {
            "sopId": sop_id,
            "cycle": body.cycle,
            "approvedBy": body.approved_by,
            "approvedAt": now,
            "items": body.items.unwrap_or_default(),
        }
    });

    let mut relay_status = "SKIPPED".to_string();
    let mut downstream: Value = Value::Null;
    match state
        .http
        .post(&state.ppmrp_sop_url)
        .header("X-Trace-Id", &event_id)
        .json(&event)
        .send()
        .await
    {
        Ok(res) => {
            let status = res.status();
            downstream = res.json::<Value>().await.unwrap_or(Value::Null);
            relay_status = if status.is_success() {
                "DELIVERED".into()
            } else {
                format!("HTTP_{}", status.as_u16())
            };
        }
        Err(err) => {
            relay_status = format!("ERROR:{err}");
            warn!("S&OP 이벤트 전달 실패 ({}): {}", state.ppmrp_sop_url, relay_status);
        }
    }

    let mut erp_relay_status = "SKIPPED".to_string();
    if let Some(erp_url) = &state.erp_sop_url {
        let mut req = state.http.post(erp_url).header("X-Trace-Id", &event_id);
        if !state.internal_secret.is_empty() {
            req = req.header("x-internal-event-secret", &state.internal_secret);
        }
        match req.json(&event).send().await {
            Ok(res) => {
                let status = res.status();
                erp_relay_status = if status.is_success() {
                    "DELIVERED".into()
                } else {
                    format!("HTTP_{}", status.as_u16())
                };
            }
            Err(err) => {
                erp_relay_status = format!("ERROR:{err}");
                warn!("ERP S&OP 이벤트 전달 실패 ({}): {}", erp_url, erp_relay_status);
            }
        }
    }

    Ok(Json(json!({
        "sopId": sop_id,
        "cycle": body.cycle,
        "eventId": event_id,
        "eventType": "com.ax.scm.sop.approved.v1",
        "relayStatus": relay_status,
        "erpRelayStatus": erp_relay_status,
        "downstream": downstream,
    })))
}

async fn list_mdm_items(State(state): State<Arc<AppState>>) -> Result<Json<Value>, AppError> {
    let rows = sqlx::query(
        "SELECT mdm_item_id, item_code, item_name, item_type, base_uom, status, company_code, source_updated_at
         FROM scm.item_references
         ORDER BY item_code ASC",
    )
    .fetch_all(&state.pool)
    .await
    .map_err(|e| AppError::internal(format!("품목 조회 오류: {e}")))?;

    let items: Vec<MdmItemRef> = rows
        .into_iter()
        .map(|r| {
            let ts: DateTime<Utc> = r.get("source_updated_at");
            MdmItemRef {
                item_id: r.get("mdm_item_id"),
                item_code: r.get("item_code"),
                item_name: r.get("item_name"),
                item_type: r.get("item_type"),
                base_uom: r.get("base_uom"),
                status: r.get("status"),
                company_code: r.get("company_code"),
                source_updated_at: ts.to_rfc3339(),
            }
        })
        .collect();
    Ok(Json(json!({ "total": items.len(), "items": items })))
}

async fn list_mdm_partners(State(state): State<Arc<AppState>>) -> Result<Json<Value>, AppError> {
    let rows = sqlx::query(
        "SELECT mdm_partner_id, partner_code, partner_name, roles, status, company_code, source_updated_at
         FROM scm.partner_references
         ORDER BY partner_code ASC",
    )
    .fetch_all(&state.pool)
    .await
    .map_err(|e| AppError::internal(format!("거래처 조회 오류: {e}")))?;

    let items: Vec<Value> = rows
        .into_iter()
        .map(|r| {
            let id: Uuid = r.get("mdm_partner_id");
            let roles: Value = r.get("roles");
            let ts: DateTime<Utc> = r.get("source_updated_at");
            json!({
                "mdm_partner_id": id,
                "partner_code": r.get::<String, _>("partner_code"),
                "partner_name": r.get::<String, _>("partner_name"),
                "roles": roles,
                "status": r.get::<String, _>("status"),
                "company_code": r.get::<String, _>("company_code"),
                "source_updated_at": ts.to_rfc3339(),
            })
        })
        .collect();
    Ok(Json(json!({ "total": items.len(), "items": items })))
}

fn parse_event_ts(raw: Option<&str>) -> DateTime<Utc> {
    raw.and_then(|s| DateTime::parse_from_rfc3339(s).ok())
        .map(|dt| dt.with_timezone(&Utc))
        .unwrap_or_else(Utc::now)
}

async fn on_item_upserted(
    State(state): State<Arc<AppState>>,
    headers: HeaderMap,
    Json(event): Json<Value>,
) -> Result<Json<Value>, AppError> {
    verify_internal_secret(&state.internal_secret, &headers)?;
    let event_id = event.get("id").and_then(|v| v.as_str()).unwrap_or("");
    let event_type = event.get("type").and_then(|v| v.as_str()).unwrap_or("com.ax.mdm.item.updated.v1");
    let data = event.get("data").and_then(|v| v.as_object());
    let item_id_str = data.and_then(|d| d.get("id")).and_then(|v| v.as_str()).unwrap_or("");
    let item_code = data.and_then(|d| d.get("itemCode")).and_then(|v| v.as_str()).unwrap_or("");

    let Ok(item_id) = Uuid::parse_str(item_id_str) else {
        return Ok(Json(json!({ "applied": false, "reason": "INVALID_PAYLOAD" })));
    };
    if event_id.is_empty() || item_code.is_empty() {
        return Ok(Json(json!({ "applied": false, "reason": "INVALID_PAYLOAD" })));
    }
    let d = data.unwrap();
    let item_name = d.get("itemName").and_then(|v| v.as_str()).unwrap_or(item_code);
    let item_type = d.get("itemType").and_then(|v| v.as_str()).unwrap_or("PRODUCT");
    let base_uom = d.get("baseUom").and_then(|v| v.as_str()).unwrap_or("EA");
    let status = d.get("status").and_then(|v| v.as_str()).unwrap_or("ACTIVE");
    let company_code = d.get("companyCode").and_then(|v| v.as_str()).unwrap_or("AX");
    let event_ts = parse_event_ts(event.get("time").and_then(|v| v.as_str()));

    let mut tx = state.pool.begin().await.map_err(|e| AppError::internal(e.to_string()))?;
    let inserted = sqlx::query(
        "INSERT INTO scm.processed_events (event_id, event_type) VALUES ($1, $2) ON CONFLICT (event_id) DO NOTHING",
    )
    .bind(event_id)
    .bind(event_type)
    .execute(&mut *tx)
    .await
    .map_err(|e| AppError::internal(e.to_string()))?
    .rows_affected();

    if inserted == 0 {
        return Ok(Json(json!({ "applied": false, "reason": "DUPLICATE_EVENT" })));
    }

    let updated = sqlx::query(
        "INSERT INTO scm.item_references
           (mdm_item_id, item_code, item_name, item_type, base_uom, status, company_code, source_updated_at, updated_at)
         VALUES ($1, $2, $3, $4, $5, $6, $7, $8, now())
         ON CONFLICT (item_code) DO UPDATE SET
           mdm_item_id = EXCLUDED.mdm_item_id,
           item_name = EXCLUDED.item_name,
           item_type = EXCLUDED.item_type,
           base_uom = EXCLUDED.base_uom,
           status = EXCLUDED.status,
           company_code = EXCLUDED.company_code,
           source_updated_at = EXCLUDED.source_updated_at,
           updated_at = now()
         WHERE scm.item_references.source_updated_at <= EXCLUDED.source_updated_at",
    )
    .bind(item_id)
    .bind(item_code)
    .bind(item_name)
    .bind(item_type)
    .bind(base_uom)
    .bind(status)
    .bind(company_code)
    .bind(event_ts)
    .execute(&mut *tx)
    .await
    .map_err(|e| AppError::internal(e.to_string()))?
    .rows_affected();

    tx.commit().await.map_err(|e| AppError::internal(e.to_string()))?;
    Ok(Json(json!({
        "applied": updated > 0,
        "reason": if updated > 0 { Value::Null } else { json!("NOOP_STALE") },
        "itemCode": item_code,
    })))
}

async fn on_item_deactivated(
    State(state): State<Arc<AppState>>,
    headers: HeaderMap,
    Json(event): Json<Value>,
) -> Result<Json<Value>, AppError> {
    verify_internal_secret(&state.internal_secret, &headers)?;
    let event_id = event.get("id").and_then(|v| v.as_str()).unwrap_or("");
    let event_type = event.get("type").and_then(|v| v.as_str()).unwrap_or("com.ax.mdm.item.deactivated.v1");
    let data = event.get("data").and_then(|v| v.as_object());
    let item_code = data.and_then(|d| d.get("itemCode")).and_then(|v| v.as_str()).unwrap_or("");
    if event_id.is_empty() || item_code.is_empty() {
        return Ok(Json(json!({ "applied": false, "reason": "INVALID_PAYLOAD" })));
    }
    let status = data.and_then(|d| d.get("status")).and_then(|v| v.as_str()).unwrap_or("INACTIVE");
    let event_ts = parse_event_ts(event.get("time").and_then(|v| v.as_str()));

    let mut tx = state.pool.begin().await.map_err(|e| AppError::internal(e.to_string()))?;
    let inserted = sqlx::query(
        "INSERT INTO scm.processed_events (event_id, event_type) VALUES ($1, $2) ON CONFLICT (event_id) DO NOTHING",
    )
    .bind(event_id)
    .bind(event_type)
    .execute(&mut *tx)
    .await
    .map_err(|e| AppError::internal(e.to_string()))?
    .rows_affected();

    if inserted == 0 {
        return Ok(Json(json!({ "applied": false, "reason": "DUPLICATE_EVENT" })));
    }

    let updated = sqlx::query(
        "UPDATE scm.item_references
         SET status = $1, source_updated_at = $2, updated_at = now()
         WHERE item_code = $3 AND source_updated_at <= $2",
    )
    .bind(status)
    .bind(event_ts)
    .bind(item_code)
    .execute(&mut *tx)
    .await
    .map_err(|e| AppError::internal(e.to_string()))?
    .rows_affected();

    tx.commit().await.map_err(|e| AppError::internal(e.to_string()))?;
    Ok(Json(json!({
        "applied": updated > 0,
        "reason": if updated > 0 { Value::Null } else { json!("NOOP_STALE") },
        "itemCode": item_code,
    })))
}

async fn on_partner_upserted(
    State(state): State<Arc<AppState>>,
    headers: HeaderMap,
    Json(event): Json<Value>,
) -> Result<Json<Value>, AppError> {
    verify_internal_secret(&state.internal_secret, &headers)?;
    let event_id = event.get("id").and_then(|v| v.as_str()).unwrap_or("");
    let event_type = event.get("type").and_then(|v| v.as_str()).unwrap_or("com.ax.mdm.partner.updated.v1");
    let data = event.get("data").and_then(|v| v.as_object());
    let partner_id_str = data
        .and_then(|d| d.get("id").or_else(|| d.get("partnerId")))
        .and_then(|v| v.as_str())
        .unwrap_or("");
    let partner_code = data.and_then(|d| d.get("partnerCode")).and_then(|v| v.as_str()).unwrap_or("");
    let partner_name = data.and_then(|d| d.get("partnerName")).and_then(|v| v.as_str()).unwrap_or("");

    let Ok(partner_id) = Uuid::parse_str(partner_id_str) else {
        return Ok(Json(json!({ "applied": false, "reason": "INVALID_PAYLOAD" })));
    };
    if event_id.is_empty() || partner_code.is_empty() || partner_name.is_empty() {
        return Ok(Json(json!({ "applied": false, "reason": "INVALID_PAYLOAD" })));
    }
    let d = data.unwrap();
    let roles = d.get("roles").cloned().filter(|v| v.is_array()).unwrap_or_else(|| json!([]));
    let status = d.get("status").and_then(|v| v.as_str()).unwrap_or("ACTIVE");
    let company_code = d.get("companyCode").and_then(|v| v.as_str()).unwrap_or("AX");
    let event_ts = parse_event_ts(event.get("time").and_then(|v| v.as_str()));

    let mut tx = state.pool.begin().await.map_err(|e| AppError::internal(e.to_string()))?;
    let inserted = sqlx::query(
        "INSERT INTO scm.processed_events (event_id, event_type) VALUES ($1, $2) ON CONFLICT (event_id) DO NOTHING",
    )
    .bind(event_id)
    .bind(event_type)
    .execute(&mut *tx)
    .await
    .map_err(|e| AppError::internal(e.to_string()))?
    .rows_affected();

    if inserted == 0 {
        return Ok(Json(json!({ "applied": false, "reason": "DUPLICATE_EVENT" })));
    }

    let updated = sqlx::query(
        "INSERT INTO scm.partner_references
           (mdm_partner_id, partner_code, partner_name, roles, status, company_code, source_updated_at, updated_at)
         VALUES ($1, $2, $3, $4, $5, $6, $7, now())
         ON CONFLICT (partner_code) DO UPDATE SET
           mdm_partner_id = EXCLUDED.mdm_partner_id,
           partner_name = EXCLUDED.partner_name,
           roles = EXCLUDED.roles,
           status = EXCLUDED.status,
           company_code = EXCLUDED.company_code,
           source_updated_at = EXCLUDED.source_updated_at,
           updated_at = now()
         WHERE scm.partner_references.source_updated_at <= EXCLUDED.source_updated_at",
    )
    .bind(partner_id)
    .bind(partner_code)
    .bind(partner_name)
    .bind(roles)
    .bind(status)
    .bind(company_code)
    .bind(event_ts)
    .execute(&mut *tx)
    .await
    .map_err(|e| AppError::internal(e.to_string()))?
    .rows_affected();

    tx.commit().await.map_err(|e| AppError::internal(e.to_string()))?;
    Ok(Json(json!({
        "applied": updated > 0,
        "reason": if updated > 0 { Value::Null } else { json!("NOOP_STALE") },
        "partnerCode": partner_code,
    })))
}
