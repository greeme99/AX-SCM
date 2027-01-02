// AX-SCM E2E 시나리오, 현장 Playbook 및 화면별 사용설명서 데이터를 정의한다.
import type { GuideBook, GuideScenario, GuideTopic } from "../components/GuideScreen";

export const SCM_SCENARIOS: GuideScenario[] = [
  {
    id: "SCM-E2E-01",
    division: "S&OP / PP·MRP",
    title: "수요·공급 계획 및 S&OP 승인 연계",
    links: [{ label: "운영 개요", href: "/" }, { label: "수요 계획", href: "/demand" }, { label: "공급 계획", href: "/supply" }],
    steps: [
      "MDM 품목·거래처 동기화 상태를 내부 이벤트 API(/api/v1/internal/events/mdm-items)로 확인합니다.",
      "운영 개요 및 수요·공급 계획 화면에서 예측 정확도와 MPS 달성률을 점검합니다.",
      "S&OP 합의 승인(POST /api/v1/sop/approve)을 실행해 PP/MRP(:3006) 및 ERP로 CloudEvent를 발행합니다.",
    ],
    expected: "PP/MRP에 com.ax.scm.sop.approved.v1 이벤트가 전달되고 상태가 DELIVERED로 반환됩니다.",
    status: "검증 완료",
  },
  {
    id: "SCM-E2E-02",
    division: "예외 / 리스크",
    title: "구매 관제 및 예외 SLA 대응",
    links: [{ label: "구매 관제", href: "/purchase" }, { label: "예외 관리", href: "/exceptions" }],
    steps: [
      "구매 관제(/purchase) 화면에서 공급사별 납기 준수율과 지연 경보를 확인합니다.",
      "예외 관리(/exceptions) 화면에서 Bullwhip·납기 경고 우선순위를 점검합니다.",
    ],
    expected: "예외 항목별 담당자와 권장 조치가 API 응답과 일치하게 표시됩니다.",
    status: "검증 완료",
  },
];

export const SCM_BOOKS: GuideBook[] = [
  {
    id: "PB-SCM",
    code: "PB-SCM-01",
    title: "SCM 운영 현장 Playbook",
    summary: "일일 수요·공급 모니터링과 주간 S&OP 합의 절차",
    audience: "수요·공급계획 담당자 / 구매 관제",
    chapters: [
      {
        id: "CH-SCM-01",
        title: "MDM 동기화 및 주간 S&OP",
        intro: "기준정보 동기화 확인부터 S&OP 승인 발행까지 순서대로 점검합니다.",
        cases: [
          {
            id: "SCM-PB-01",
            question: "MDM 품목·거래처가 SCM에 정상 동기화되었는가?",
            path: [{ label: "운영 개요", href: "/" }],
            steps: [{ text: "ax-scm-api /api/v1/internal/events/mdm-items 및 mdm-partners 응답 건수를 점검합니다." }],
            check: "Golden Master 기준 품목·거래처가 조회됩니다.",
            more: [{ label: "API", value: "GET /api/v1/internal/events/mdm-items" }],
          },
          {
            id: "SCM-PB-02",
            question: "주간 수요 예측 편차와 공급 제약을 검토했는가?",
            path: [{ label: "수요 계획", href: "/demand" }, { label: "공급 계획", href: "/supply" }],
            steps: [
              { text: "수요 계획(/demand)에서 고객·영업 예측과 실제 주문 편차율을 확인합니다." },
              { text: "공급 계획(/supply) 검토 후 S&OP 승인을 실행합니다." },
            ],
            check: "예측 정확도와 MPS 달성률 KPI가 표시됩니다.",
            more: [{ label: "계약", value: "com.ax.scm.sop.approved.v1" }],
          },
          {
            id: "SCM-PB-03",
            question: "구매 리스크 및 예외 경보를 확인했는가?",
            path: [{ label: "구매 관제", href: "/purchase" }, { label: "예외 관리", href: "/exceptions" }],
            steps: [{ text: "예외 관리(/exceptions)에서 Warning/Critical 경보의 담당자 조치를 확인합니다." }],
            check: "경보별 담당자와 권장 조치가 표시됩니다.",
            more: [{ label: "SLA", value: "Critical 24시간 이내 대응" }],
          },
        ],
      },
    ],
  },
];

export const SCM_MANUAL: GuideTopic[] = [
  {
    id: "MAN-SCM-01",
    title: "운영 개요 (/)",
    purpose: "예측 정확도, MPS 달성률, 납기 준수율, 재고 회전 KPI 및 실시간 경보를 확인합니다.",
    links: [{ label: "운영 개요 열기", href: "/" }],
    steps: ["상단 KPI 카드에서 임계값 초과 경보 여부를 확인합니다.", "최근 12일 수요·계획·출하 추이를 점검합니다."],
    terms: [{ term: "Bullwhip 계수", meaning: "고객 예측 변동 대비 실제 주문 변동의 증폭 비율" }],
    knowledge: ["SCM API(Rust ax-scm-api :4090)가 KPI와 경보를 계산해 제공합니다."],
  },
  {
    id: "MAN-SCM-02",
    title: "수요·공급 계획 (/demand, /supply)",
    purpose: "일별 수요·MPS 실적 추이와 S&OP 합의 안건을 조회합니다.",
    links: [{ label: "수요 계획", href: "/demand" }, { label: "공급 계획", href: "/supply" }],
    steps: ["수요 편차율을 확인한 뒤 공급 계획에서 MPS 실적과 출하량을 대조합니다."],
    terms: [{ term: "MPS 달성률", meaning: "주생산계획 대비 실제 생산실적 달성 비율" }],
    knowledge: ["S&OP 승인 시 PP/MRP(:3006)로 CloudEvent가 전달됩니다."],
  },
  {
    id: "MAN-SCM-03",
    title: "구매 관제·예외·KPI (/purchase, /exceptions, /kpis)",
    purpose: "공급사별 발주·입고 진행, 예외 우선순위 및 전사 KPI 소유권을 점검합니다.",
    links: [{ label: "구매 관제", href: "/purchase" }, { label: "예외 관리", href: "/exceptions" }, { label: "KPI 분석", href: "/kpis" }],
    steps: ["지연 공급사 경보를 확인하고 예외 우선순위 탭에서 담당자를 지정합니다."],
    terms: [{ term: "파생 리스크", meaning: "ERP 발주 원장을 변경하지 않고 SCM이 탐지한 납기 위험" }],
    knowledge: ["발주 원장은 ERP 소유이며 SCM은 리스크 관제만 수행합니다."],
  },
];
