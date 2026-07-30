// Streamlit 잔여 화면의 운영 데이터를 웹 전용 읽기 모델로 조합한다.
import { Injectable } from "@nestjs/common";
import { OverviewService } from "./overview.service";
import type { Alert, Kpi, ViewKey, ViewModel, ViewSection } from "./overview.types";

@Injectable()
export class ViewsService {
  constructor(private readonly overviewService: OverviewService) {}

  getView(key: ViewKey): ViewModel {
    const overview = this.overviewService.getOverview();
    const definitions: Record<ViewKey, Omit<ViewModel, "key" | "kpis" | "alerts">> = {
      demand: {
        title: "수요계획",
        description: "고객·영업 예측과 실제 주문의 편차를 검토하고 합의 수요를 관리합니다.",
        sections: [
          section("예측 실행 현황", "수요예측, 실제 주문, 오차율을 주별로 대조합니다.", ["기준일", "고객 예측", "영업 예측", "실제 주문", "편차율"], overview.trend.map((point) => [point.date, quantity(point.demand + 18), quantity(point.plan - 24), quantity(point.demand), `${percent(Math.abs(point.plan - 24 - point.demand) / point.demand)}%`])),
          section("합의 수요 버전", "확정 시 PP/MRP와 ERP에 발행할 계획 버전을 관리합니다.", ["버전", "버킷", "상태", "소유", "다음 작업"], [["DF-2026-W31", "주", "검토 중", "수요계획", "영업 합의"], ["DF-2026-W30", "주", "발행 완료", "수요계획", "계획 전달"]]),
        ],
        note: "수요예측 확정 이벤트는 `com.ax.scm.demand-forecast.published.v1` 계약으로 PP/MRP와 ERP에 전달합니다.",
      },
      supply: {
        title: "공급계획",
        description: "수요에 대응하는 공급계획과 MPS 실행 수준을 주 단위로 대조합니다.",
        sections: [
          section("공급·MPS 실행", "공급계획, MPS 계획, 생산실적, 출고량을 확인합니다.", ["기준일", "수요", "MPS 계획", "생산 실적", "출하"], overview.trend.map((point) => [point.date, quantity(point.demand), quantity(point.plan), quantity(point.plan - 12), quantity(point.shipment)])),
          section("S&OP 합의", "공급계획 확정 전 병목과 의사결정 항목을 추적합니다.", ["안건", "영향", "담당", "상태", "핸드오프"], [["P002 공급 제약", "납기 위험", "생산계획", "검토 중", "MPS 입력"], ["완제품 재고 보충", "재고 안전선", "구매", "합의", "공급계획 발행"]]),
        ],
        note: "주 버킷 확정 공급계획은 `com.ax.scm.supply-plan.published.v1`으로 PP/MRP MPS 입력에 전달합니다.",
      },
      purchase: {
        title: "구매관제",
        description: "ERP 구매 발주와 WMS 입고를 소비해 공급사 납기·리스크를 파생 관제합니다.",
        sections: [
          section("구매 실행 현황", "계획, 발주, 입고 진행을 공급사 기준으로 검토합니다.", ["공급사", "계획 대비 발주", "발주 대비 입고", "납기 준수", "리스크"], [["A전자", "98.2%", "93.1%", "96.0%", "정상"], ["B부품", "100.0%", "84.0%", "88.0%", "Warning"], ["C소재", "96.5%", "90.0%", "92.0%", "Warning"]]),
          section("구매 리스크", "발주 원장을 변경하지 않고 파생 리스크와 권장 조치만 제공합니다.", ["레벨", "공급사", "감지 조건", "담당", "권장 조치"], [["Warning", "B부품", "확정 납기 3일 지연", "구매", "대체 조달 검토"], ["Warning", "C소재", "입고 실적 부족", "SCM 운영", "공급사 확약 요청"]]),
        ],
        note: "구매 발주 원장은 ERP 소유이며 SCM은 `com.ax.scm.supply-risk.flagged.v1` 파생 이벤트만 발행합니다.",
      },
      exceptions: {
        title: "예외관리",
        description: "수요·공급·재고·납기 위험을 우선순위와 담당자 기준으로 대응합니다.",
        sections: [
          section("예외 우선순위", "영향도와 SLA를 기준으로 대응 순서를 정합니다.", ["레벨", "영역", "예외", "담당", "권장 조치"], overview.alerts.map((alert) => [alert.level, alert.category, alert.message, alert.owner, alert.action])),
          section("운영 대사", "재고·출고·생산지표에서 탐지한 파생 위험을 확인합니다.", ["대상", "판정", "영향", "상태", "다음 조치"], [["P001", "안전재고 임박", "출고 부족", "Open", "보충 계획 확인"], ["P003", "MPS 변동", "계획 지연", "In Progress", "생산 가능량 검토"]]),
        ],
        note: "예외 조치와 SLA 이력은 PostgreSQL 적용 후 API 명령으로만 변경하며 Streamlit 파일 상태는 더 이상 쓰지 않습니다.",
      },
      kpis: {
        title: "KPI 분석",
        description: "SCM 운영 지표를 확인하고 EIS로 이관할 전사 KPI와 도메인 파생 지표를 구분합니다.",
        sections: [
          section("KPI 추이", "최근 12일 주문, 계획, 출하의 실행 추이를 확인합니다.", ["기준일", "주문", "계획", "출하", "계획 대비 출하"], overview.trend.map((point) => [point.date, quantity(point.demand), quantity(point.plan), quantity(point.shipment), `${percent(point.shipment / point.plan)}%`])),
          section("소유권", "전사 정의 KPI와 SCM 운영 파생 KPI를 구분합니다.", ["지표", "분류", "소유", "사용 목적"], [["재고 회전", "운영 파생", "EIS/Data Platform", "SCM 모니터링"], ["납기 준수율", "운영 파생", "EIS/Data Platform", "예외 대응"], ["예측 정확도", "SCM 계획", "SCM", "수요 합의"]]),
        ],
        note: "전사 KPI 정의·집계의 원천은 EIS/Data Platform이며 SCM은 운영 모니터링을 위한 파생 뷰만 유지합니다.",
      },
      administration: {
        title: "관리설정",
        description: "KPI 임계값, 예외 SLA, 전환 상태를 관리하고 변경 이력을 남깁니다.",
        sections: [
          section("현재 판정 기준", "설정 값은 PostgreSQL 적용 전 읽기 전용 전환 기준으로 표시합니다.", ["설정", "현재값", "용도", "상태"], [["예측 정확도 주의", "90.0%", "수요 경보", "전환 준비"], ["납기 목표", "95.0%", "공급 경보", "전환 준비"], ["Critical SLA", "24시간", "예외 대응", "전환 준비"]]),
          section("전환 감사", "기존 파일 기반 상태를 대체할 API 감사 기록의 기준입니다.", ["시각", "대상", "작업", "수행자", "결과"], [["2026-07-31", "SCM API", "운영 개요 이식", "SCM 관리자", "완료"], ["2026-07-31", "SCM Web", "독립 포털 이식", "SCM 관리자", "완료"]]),
        ],
        note: "설정 저장과 조치 갱신은 PostgreSQL migration 적용 뒤 OIDC 권한을 포함한 명령 API로 활성화합니다.",
      },
    };
    const definition = definitions[key];
    return { key, ...definition, kpis: selectKpis(key, overview.kpis), alerts: key === "exceptions" ? overview.alerts : [] };
  }
}

function selectKpis(key: ViewKey, kpis: Kpi[]): Kpi[] {
  const keys: Record<ViewKey, string[]> = { demand: ["forecastAccuracy"], supply: ["mpsAdherence", "onTimeRate"], purchase: ["onTimeRate", "inventoryTurnover"], exceptions: ["onTimeRate"], kpis: kpis.map((kpi) => kpi.key), administration: ["forecastAccuracy", "mpsAdherence"] };
  return kpis.filter((kpi) => keys[key].includes(kpi.key));
}

function section(title: string, description: string, columns: string[], rows: string[][]): ViewSection {
  return { title, description, columns, rows };
}

function quantity(value: number): string { return Math.round(value).toLocaleString("ko-KR"); }
function percent(value: number): string { return (value * 100).toFixed(1); }
