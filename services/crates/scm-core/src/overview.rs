// SCM 운영 개요 KPI 산식과 도메인 뷰 모델 생성 로직을 구현한다.
use chrono::{DateTime, Duration, TimeZone, Utc};
use serde::Serialize;

#[derive(Debug, Clone, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct DailyRecord {
    pub date: String,
    pub customer_forecast: i64,
    pub sales_forecast: i64,
    pub actual_order: i64,
    pub mps_plan: i64,
    pub mps_actual: i64,
    pub shipments: i64,
    pub inventory: i64,
    pub on_time: bool,
}

#[derive(Debug, Clone, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Kpi {
    pub key: String,
    pub label: String,
    pub value: String,
    pub tone: String,
    pub description: String,
}

#[derive(Debug, Clone, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Alert {
    pub level: String,
    pub category: String,
    pub message: String,
    pub action: String,
    pub owner: String,
    pub priority_score: i32,
}

#[derive(Debug, Clone, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct TrendPoint {
    pub date: String,
    pub demand: i64,
    pub plan: i64,
    pub shipment: i64,
}

#[derive(Debug, Clone, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct OverviewResponse {
    pub generated_at: String,
    pub source: String,
    pub kpis: Vec<Kpi>,
    pub alerts: Vec<Alert>,
    pub trend: Vec<TrendPoint>,
}

#[derive(Debug, Clone, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct ViewSection {
    pub title: String,
    pub description: String,
    pub columns: Vec<String>,
    pub rows: Vec<Vec<String>>,
}

#[derive(Debug, Clone, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct ViewModel {
    pub key: String,
    pub title: String,
    pub description: String,
    pub kpis: Vec<Kpi>,
    pub sections: Vec<ViewSection>,
    pub alerts: Vec<Alert>,
    pub note: String,
}

pub fn build_development_records() -> Vec<DailyRecord> {
    let start: DateTime<Utc> = Utc.with_ymd_and_hms(2026, 6, 1, 0, 0, 0).unwrap();
    (0..60)
        .map(|index| {
            let idx = index as f64;
            let base = 940 + index * 3 + ((idx / 5.0).sin() * 55.0).round() as i64;
            let sales_forecast = base + ((idx / 4.0).cos() * 26.0).round() as i64;
            let actual_order = base + ((idx / 3.0).sin() * 42.0).round() as i64;
            let mps_plan = sales_forecast + 24;
            let mps_actual = mps_plan - 12 + ((idx / 6.0).cos() * 18.0).round() as i64;
            let shipments = actual_order.min(mps_actual + 8);
            let inventory = 1450 + ((idx / 8.0).sin() * 160.0).round() as i64 + (mps_actual - actual_order);
            let date = (start + Duration::days(index)).format("%Y-%m-%d").to_string();
            DailyRecord {
                date,
                customer_forecast: base + 18,
                sales_forecast,
                actual_order,
                mps_plan,
                mps_actual,
                shipments,
                inventory,
                on_time: index % 14 != 0,
            }
        })
        .collect()
}

pub fn forecast_accuracy(records: &[DailyRecord]) -> f64 {
    if records.is_empty() {
        return 0.0;
    }
    let total: f64 = records
        .iter()
        .map(|r| (r.sales_forecast - r.actual_order).abs() as f64 / (r.actual_order.max(1) as f64))
        .sum();
    ((1.0 - total / records.len() as f64) * 100.0).max(0.0)
}

pub fn mps_adherence(records: &[DailyRecord]) -> f64 {
    let plan: f64 = records.iter().map(|r| r.mps_plan as f64).sum();
    if plan == 0.0 {
        return 0.0;
    }
    let actual: f64 = records.iter().map(|r| r.mps_actual as f64).sum();
    ((1.0 - (actual - plan).abs() / plan) * 100.0).max(0.0)
}

pub fn on_time_rate(records: &[DailyRecord]) -> f64 {
    if records.is_empty() {
        return 0.0;
    }
    let count = records.iter().filter(|r| r.on_time).count() as f64;
    (count / records.len() as f64) * 100.0
}

pub fn inventory_turnover(records: &[DailyRecord]) -> f64 {
    if records.is_empty() {
        return 0.0;
    }
    let inventory: f64 = records.iter().map(|r| r.inventory as f64).sum::<f64>() / records.len() as f64;
    let shipments: f64 = records.iter().map(|r| r.shipments as f64).sum();
    if inventory == 0.0 {
        0.0
    } else {
        (shipments / inventory) * (30.0 / records.len() as f64)
    }
}

pub fn bullwhip(records: &[DailyRecord]) -> f64 {
    if records.len() < 2 {
        return 0.0;
    }
    let variation = |values: &[f64]| -> f64 {
        let avg = values.iter().sum::<f64>() / values.len() as f64;
        values.iter().map(|v| (v - avg).powi(2)).sum::<f64>() / values.len() as f64
    };
    let cust_ratios: Vec<f64> = records
        .windows(2)
        .map(|w| (w[1].customer_forecast - w[0].customer_forecast) as f64 / w[0].customer_forecast.max(1) as f64)
        .collect();
    let order_ratios: Vec<f64> = records
        .windows(2)
        .map(|w| (w[1].actual_order - w[0].actual_order) as f64 / w[0].actual_order.max(1) as f64)
        .collect();
    let demand_var = variation(&cust_ratios);
    if demand_var == 0.0 {
        0.0
    } else {
        variation(&order_ratios) / demand_var
    }
}

pub fn get_kpis(records: &[DailyRecord]) -> Vec<Kpi> {
    let accuracy = forecast_accuracy(records);
    let adherence = mps_adherence(records);
    let on_time = on_time_rate(records);
    let turnover = inventory_turnover(records);
    vec![
        Kpi {
            key: "forecastAccuracy".into(),
            label: "예측 정확도".into(),
            value: format!("{accuracy:.1}%"),
            tone: if accuracy >= 90.0 { "good" } else { "warning" }.into(),
            description: "영업예측과 실제 주문의 일별 정합성".into(),
        },
        Kpi {
            key: "mpsAdherence".into(),
            label: "MPS 달성률".into(),
            value: format!("{adherence:.1}%"),
            tone: if adherence >= 95.0 { "good" } else { "warning" }.into(),
            description: "계획 대비 생산실적 달성 수준".into(),
        },
        Kpi {
            key: "onTimeRate".into(),
            label: "납기 준수율".into(),
            value: format!("{on_time:.1}%"),
            tone: if on_time >= 95.0 { "good" } else { "warning" }.into(),
            description: "출하 약속 준수 비율".into(),
        },
        Kpi {
            key: "inventoryTurnover".into(),
            label: "재고 회전".into(),
            value: format!("{turnover:.1}회"),
            tone: if turnover >= 5.0 { "good" } else { "neutral" }.into(),
            description: "최근 기간 출하 기준 재고 효율".into(),
        },
    ]
}

pub fn get_alerts(records: &[DailyRecord]) -> Vec<Alert> {
    let mut alerts = Vec::new();
    let coefficient = bullwhip(records);
    let accuracy = forecast_accuracy(records);
    let on_time = on_time_rate(records);
    if coefficient > 1.3 {
        alerts.push(Alert {
            level: "Critical".into(),
            category: "수요".into(),
            message: format!("Bullwhip 계수 {coefficient:.2}"),
            action: "수요 변동과 공급계획 재검토".into(),
            owner: "수요계획".into(),
            priority_score: 115,
        });
    }
    if accuracy < 90.0 {
        alerts.push(Alert {
            level: "Warning".into(),
            category: "수요".into(),
            message: format!("예측 정확도 {accuracy:.1}%"),
            action: "고객·영업 예측 편차 확인".into(),
            owner: "영업/수요계획".into(),
            priority_score: 74,
        });
    }
    if on_time < 95.0 {
        alerts.push(Alert {
            level: "Warning".into(),
            category: "납기".into(),
            message: format!("납기 준수율 {on_time:.1}%"),
            action: "생산·물류 병목 확인".into(),
            owner: "SCM 운영".into(),
            priority_score: 70,
        });
    }
    if alerts.is_empty() {
        alerts.push(Alert {
            level: "Info".into(),
            category: "운영".into(),
            message: "핵심 KPI가 임계값 안에 있습니다.".into(),
            action: "정상 모니터링 유지".into(),
            owner: "SCM 운영".into(),
            priority_score: 10,
        });
    }
    alerts
}

pub fn get_overview() -> OverviewResponse {
    let records = build_development_records();
    let start = records.len().saturating_sub(12);
    let trend = records[start..]
        .iter()
        .map(|r| TrendPoint {
            date: r.date.clone(),
            demand: r.actual_order,
            plan: r.mps_plan,
            shipment: r.shipments,
        })
        .collect();
    OverviewResponse {
        generated_at: Utc::now().to_rfc3339(),
        source: "rust-ax-scm-api".into(),
        kpis: get_kpis(&records),
        alerts: get_alerts(&records),
        trend,
    }
}

fn format_qty(val: i64) -> String {
    let s = val.abs().to_string();
    let mut out = String::new();
    for (i, ch) in s.chars().rev().enumerate() {
        if i > 0 && i % 3 == 0 {
            out.push(',');
        }
        out.push(ch);
    }
    if val < 0 {
        out.push('-');
    }
    out.chars().rev().collect()
}

fn s_vec(items: &[&str]) -> Vec<String> {
    items.iter().map(|s| (*s).to_string()).collect()
}

fn make_section(title: &str, description: &str, columns: &[&str], rows: Vec<Vec<String>>) -> ViewSection {
    ViewSection {
        title: title.into(),
        description: description.into(),
        columns: s_vec(columns),
        rows,
    }
}

pub fn get_view(key: &str) -> Option<ViewModel> {
    let overview = get_overview();
    let select_kpis = |wanted: &[&str]| -> Vec<Kpi> {
        overview.kpis.iter().filter(|k| wanted.contains(&k.key.as_str())).cloned().collect()
    };

    match key {
        "demand" => Some(ViewModel {
            key: "demand".into(),
            title: "수요계획".into(),
            description: "고객·영업 예측과 실제 주문의 편차를 검토하고 합의 수요를 관리합니다.".into(),
            kpis: select_kpis(&["forecastAccuracy"]),
            sections: vec![
                make_section(
                    "예측 실행 현황",
                    "수요예측, 실제 주문, 오차율을 주별로 대조합니다.",
                    &["기준일", "고객 예측", "영업 예측", "실제 주문", "편차율"],
                    overview.trend.iter().map(|p| {
                        let pct = ((p.plan - 24 - p.demand).abs() as f64 / p.demand.max(1) as f64) * 100.0;
                        vec![p.date.clone(), format_qty(p.demand + 18), format_qty(p.plan - 24), format_qty(p.demand), format!("{pct:.1}%")]
                    }).collect(),
                ),
                make_section(
                    "합의 수요 버전",
                    "확정 시 PP/MRP와 ERP에 발행할 계획 버전을 관리합니다.",
                    &["버전", "버킷", "상태", "소유", "다음 작업"],
                    vec![
                        s_vec(&["DF-2026-W31", "주", "검토 중", "수요계획", "영업 합의"]),
                        s_vec(&["DF-2026-W30", "주", "발행 완료", "수요계획", "계획 전달"]),
                    ],
                ),
            ],
            alerts: vec![],
            note: "수요예측 확정 이벤트는 `com.ax.scm.demand-forecast.published.v1` 계약으로 PP/MRP와 ERP에 전달합니다.".into(),
        }),
        "supply" => Some(ViewModel {
            key: "supply".into(),
            title: "공급계획".into(),
            description: "수요에 대응하는 공급계획과 MPS 실행 수준을 주 단위로 대조합니다.".into(),
            kpis: select_kpis(&["mpsAdherence", "onTimeRate"]),
            sections: vec![
                make_section(
                    "공급·MPS 실행",
                    "공급계획, MPS 계획, 생산실적, 출고량을 확인합니다.",
                    &["기준일", "수요", "MPS 계획", "생산 실적", "출하"],
                    overview.trend.iter().map(|p| {
                        vec![p.date.clone(), format_qty(p.demand), format_qty(p.plan), format_qty(p.plan - 12), format_qty(p.shipment)]
                    }).collect(),
                ),
                make_section(
                    "S&OP 합의",
                    "공급계획 확정 전 병목과 의사결정 항목을 추적합니다.",
                    &["안건", "영향", "담당", "상태", "핸드오프"],
                    vec![
                        s_vec(&["P002 공급 제약", "납기 위험", "생산계획", "검토 중", "MPS 입력"]),
                        s_vec(&["완제품 재고 보충", "재고 안전선", "구매", "합의", "공급계획 발행"]),
                    ],
                ),
            ],
            alerts: vec![],
            note: "주 버킷 확정 공급계획은 `com.ax.scm.supply-plan.published.v1`으로 PP/MRP MPS 입력에 전달합니다.".into(),
        }),
        "purchase" => Some(ViewModel {
            key: "purchase".into(),
            title: "구매관제".into(),
            description: "ERP 구매 발주와 WMS 입고를 소비해 공급사 납기·리스크를 파생 관제합니다.".into(),
            kpis: select_kpis(&["onTimeRate", "inventoryTurnover"]),
            sections: vec![
                make_section(
                    "구매 실행 현황",
                    "계획, 발주, 입고 진행을 공급사 기준으로 검토합니다.",
                    &["공급사", "계획 대비 발주", "발주 대비 입고", "납기 준수", "리스크"],
                    vec![
                        s_vec(&["A전자", "98.2%", "93.1%", "96.0%", "정상"]),
                        s_vec(&["B부품", "100.0%", "84.0%", "88.0%", "Warning"]),
                        s_vec(&["C소재", "96.5%", "90.0%", "92.0%", "Warning"]),
                    ],
                ),
                make_section(
                    "구매 리스크",
                    "발주 원장을 변경하지 않고 파생 리스크와 권장 조치만 제공합니다.",
                    &["레벨", "공급사", "감지 조건", "담당", "권장 조치"],
                    vec![
                        s_vec(&["Warning", "B부품", "확정 납기 3일 지연", "구매", "대체 조달 검토"]),
                        s_vec(&["Warning", "C소재", "입고 실적 부족", "SCM 운영", "공급사 확약 요청"]),
                    ],
                ),
            ],
            alerts: vec![],
            note: "구매 발주 원장은 ERP 소유이며 SCM은 `com.ax.scm.supply-risk.flagged.v1` 파생 이벤트만 발행합니다.".into(),
        }),
        "exceptions" => Some(ViewModel {
            key: "exceptions".into(),
            title: "예외관리".into(),
            description: "수요·공급·재고·납기 위험을 우선순위와 담당자 기준으로 대응합니다.".into(),
            kpis: select_kpis(&["onTimeRate"]),
            sections: vec![
                make_section(
                    "예외 우선순위",
                    "영향도와 SLA를 기준으로 대응 순서를 정합니다.",
                    &["레벨", "영역", "예외", "담당", "권장 조치"],
                    overview.alerts.iter().map(|a| {
                        vec![a.level.clone(), a.category.clone(), a.message.clone(), a.owner.clone(), a.action.clone()]
                    }).collect(),
                ),
                make_section(
                    "운영 대사",
                    "재고·출고·생산지표에서 탐지한 파생 위험을 확인합니다.",
                    &["대상", "판정", "영향", "상태", "다음 조치"],
                    vec![
                        s_vec(&["P001", "안전재고 임박", "출고 부족", "Open", "보충 계획 확인"]),
                        s_vec(&["P003", "MPS 변동", "계획 지연", "In Progress", "생산 가능량 검토"]),
                    ],
                ),
            ],
            alerts: overview.alerts,
            note: "예외 조치와 SLA 이력은 PostgreSQL + Rust API 명령으로 관리합니다.".into(),
        }),
        "kpis" => Some(ViewModel {
            key: "kpis".into(),
            title: "KPI 분석".into(),
            description: "SCM 운영 지표를 확인하고 EIS로 이관할 전사 KPI와 도메인 파생 지표를 구분합니다.".into(),
            kpis: overview.kpis.clone(),
            sections: vec![
                make_section(
                    "KPI 추이",
                    "최근 12일 주문, 계획, 출하의 실행 추이를 확인합니다.",
                    &["기준일", "주문", "계획", "출하", "계획 대비 출하"],
                    overview.trend.iter().map(|p| {
                        let pct = (p.shipment as f64 / p.plan.max(1) as f64) * 100.0;
                        vec![p.date.clone(), format_qty(p.demand), format_qty(p.plan), format_qty(p.shipment), format!("{pct:.1}%")]
                    }).collect(),
                ),
                make_section(
                    "소유권",
                    "전사 정의 KPI와 SCM 운영 파생 KPI를 구분합니다.",
                    &["지표", "분류", "소유", "사용 목적"],
                    vec![
                        s_vec(&["재고 회전", "운영 파생", "EIS/Data Platform", "SCM 모니터링"]),
                        s_vec(&["납기 준수율", "운영 파생", "EIS/Data Platform", "예외 대응"]),
                        s_vec(&["예측 정확도", "SCM 계획", "SCM", "수요 합의"]),
                    ],
                ),
            ],
            alerts: vec![],
            note: "전사 KPI 정의·집계의 원천은 EIS/Data Platform이며 SCM은 운영 모니터링을 위한 파생 뷰만 유지합니다.".into(),
        }),
        "administration" => Some(ViewModel {
            key: "administration".into(),
            title: "관리설정".into(),
            description: "KPI 임계값, 예외 SLA, 전환 상태를 관리하고 변경 이력을 남깁니다.".into(),
            kpis: select_kpis(&["forecastAccuracy", "mpsAdherence"]),
            sections: vec![
                make_section(
                    "현재 판정 기준",
                    "PostgreSQL + Rust API 기준으로 운영 임계값을 표시합니다.",
                    &["설정", "현재값", "용도", "상태"],
                    vec![
                        s_vec(&["예측 정확도 주의", "90.0%", "수요 경보", "활성"]),
                        s_vec(&["납기 목표", "95.0%", "공급 경보", "활성"]),
                        s_vec(&["Critical SLA", "24시간", "예외 대응", "활성"]),
                    ],
                ),
                make_section(
                    "전환 감사",
                    "Rust API 전환 이력 및 감사 기록입니다.",
                    &["시각", "대상", "작업", "수행자", "결과"],
                    vec![
                        s_vec(&["2026-07-31", "SCM API", "운영 개요 이식", "SCM 관리자", "완료"]),
                        s_vec(&["2027-01-02", "SCM API", "Rust Multi-Crate 전환", "SCM 관리자", "완료"]),
                    ],
                ),
            ],
            alerts: vec![],
            note: "PostgreSQL scm 스키마와 Rust API(ax-scm-api)로 운영 중입니다.".into(),
        }),
        _ => None,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn overview_and_views_work() {
        let ov = get_overview();
        assert_eq!(ov.kpis.len(), 4);
        assert_eq!(ov.trend.len(), 12);
        assert!(!ov.alerts.is_empty());
        for key in ["demand", "supply", "purchase", "exceptions", "kpis", "administration"] {
            assert!(get_view(key).is_some());
        }
        assert!(get_view("unknown").is_none());
    }
}
