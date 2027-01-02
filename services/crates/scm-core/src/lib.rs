// SCM 공통 에러(RFC 7807), 내부 이벤트 인증 및 KPI/뷰 도메인 모듈을 제공한다.
pub mod overview;

use axum::{
    http::{HeaderMap, StatusCode},
    response::{IntoResponse, Response},
    Json,
};
use serde::Serialize;

#[derive(Debug, Serialize)]
pub struct ProblemDetails {
    #[serde(rename = "type")]
    pub problem_type: String,
    pub title: String,
    pub status: u16,
    pub detail: String,
}

#[derive(Debug)]
pub struct AppError {
    pub status: StatusCode,
    pub title: String,
    pub detail: String,
}

impl AppError {
    pub fn bad_request(detail: impl Into<String>) -> Self {
        Self { status: StatusCode::BAD_REQUEST, title: "Bad Request".into(), detail: detail.into() }
    }

    pub fn unauthorized(detail: impl Into<String>) -> Self {
        Self { status: StatusCode::UNAUTHORIZED, title: "Unauthorized".into(), detail: detail.into() }
    }

    pub fn not_found(detail: impl Into<String>) -> Self {
        Self { status: StatusCode::NOT_FOUND, title: "Not Found".into(), detail: detail.into() }
    }

    pub fn internal(detail: impl Into<String>) -> Self {
        Self { status: StatusCode::INTERNAL_SERVER_ERROR, title: "Internal Server Error".into(), detail: detail.into() }
    }
}

impl IntoResponse for AppError {
    fn into_response(self) -> Response {
        let body = ProblemDetails {
            problem_type: format!("https://ax-ep.local/problems/{}", self.status.as_u16()),
            title: self.title,
            status: self.status.as_u16(),
            detail: self.detail,
        };
        (self.status, Json(body)).into_response()
    }
}

/// X-Internal-Event-Secret 헤더를 검증한다.
pub fn verify_internal_secret(expected: &str, headers: &HeaderMap) -> Result<(), AppError> {
    if expected.is_empty() {
        return Ok(());
    }
    let provided = headers
        .get("x-internal-event-secret")
        .and_then(|v| v.to_str().ok())
        .unwrap_or("");
    if provided != expected {
        return Err(AppError::unauthorized("유효하지 않은 X-Internal-Event-Secret 헤더입니다"));
    }
    Ok(())
}
