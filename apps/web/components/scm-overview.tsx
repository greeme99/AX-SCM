"use client";
// SCM 운영 개요를 API에서 읽어 독립 포털 화면으로 표시한다.
import { useEffect, useState } from "react";
import {
  DashboardKpiGrid,
  DashboardMenuGrid,
  DashboardSection,
  type DashboardKpi,
  type DashboardStatus,
} from "./ax-dashboard";
import { GuideMenu } from "./GuideMenu";

type Kpi = { key: string; label: string; value: string; tone: "good" | "warning" | "neutral"; description: string };
type Alert = { level: "Critical" | "Warning" | "Info"; category: string; message: string; action: string; owner: string; priorityScore: number };
type Trend = { date: string; demand: number; plan: number; shipment: number };
type Overview = { generatedAt: string; source: string; kpis: Kpi[]; alerts: Alert[]; trend: Trend[] };

const apiBaseUrl = process.env.NEXT_PUBLIC_SCM_API_URL ?? "http://localhost:4090/api/v1";

export function ScmOverview() {
  const [overview, setOverview] = useState<Overview | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    fetch(`${apiBaseUrl}/scm/overview`, { signal: controller.signal, cache: "no-store" })
      .then(async (response) => {
        if (!response.ok) throw new Error("SCM API 응답을 확인할 수 없습니다.");
        return response.json() as Promise<Overview>;
      })
      .then(setOverview)
      .catch((reason: unknown) => {
        if (reason instanceof DOMException && reason.name === "AbortError") return;
        setError(reason instanceof Error ? reason.message : "SCM API 연결에 실패했습니다.");
      });
    return () => controller.abort();
  }, []);

  return (
    <main className="portal-shell">
      <header className="portal-header">
        <div className="portal-brand"><strong>AX-SCM</strong><span>SCM HQ</span></div>
        <div className="portal-tools"><span className="portal-search">⌕ 수요, 공급, 구매, 예외 검색</span><GuideMenu /><span>● SCM 관리자</span></div>
      </header>
      <nav className="portal-nav" aria-label="SCM 업무 메뉴"><a href="/" title="홈"><svg className="ax-ico" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M15 21v-8a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v8"/><path d="M3 10a2 2 0 0 1 .709-1.528l7-5.999a2 2 0 0 1 2.582 0l7 5.999A2 2 0 0 1 21 10v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/></svg></a><a href="/">☆ MY</a><span className="portal-nav-divider"></span><a className="active" aria-current="page" href="/">운영 개요</a><a href="/demand">수요 계획</a><a href="/supply">공급 계획</a><a href="/purchase">구매 관제</a><a href="/exceptions">예외 관리</a><a href="/kpis">KPI 분석</a><a href="/administration">관리 설정</a></nav>
      <div className="workspace">
        <aside className="sidebar">
          <div className="sidebar-title"><strong>운영 개요</strong><small>3개 그룹 · 8개 메뉴</small></div>
          <section><h2>계획 운영</h2><a href="/">• 운영 개요</a><a href="/demand">• 수요 예측</a><a href="/supply">• 공급 계획</a></section>
          <section><h2>관제·분석</h2><a href="/purchase">• 구매 관제</a><a href="/exceptions">• 예외 관리</a><a href="/kpis">• KPI 추적</a></section>
          <section><h2>연계 상태</h2><span>• ERP 구매 소비</span><span>• PP/MRP 계획 전달</span></section>
        </aside>
        <section className="content">
          <div className="page-heading"><div><p>SCM OPERATIONS</p><h1>운영 개요</h1><span>수요·공급계획과 예외를 API 기준으로 실시간 조회합니다.</span></div><div className="api-status"><b>{overview ? "API 연결됨" : error ? "API 연결 실패" : "API 연결 중"}</b><small>{overview ? `갱신 ${new Date(overview.generatedAt).toLocaleTimeString("ko-KR")}` : "SCM API 4090"}</small></div></div>
          {error ? <div className="error-box">{error}<br /><small>API를 `pnpm dev:api`로 먼저 실행하세요.</small></div> : null}
          {!overview && !error ? <div className="loading-box">운영 KPI와 경보를 불러오는 중입니다.</div> : null}
          {overview ? <OverviewContent overview={overview} /> : null}
        </section>
      </div>
    </main>
  );
}

// SCM API의 tone을 전사 대시보드 상태값으로 매핑한다.
const TONE_TO_STATUS: Record<Kpi["tone"], DashboardStatus> = {
  good: "normal",
  warning: "warning",
  neutral: "normal",
};

// 경보 심각도에 따라 KPI 카드의 상태를 보강한다. Critical 경보가 있는 범주는 위험으로 본다.
function statusForKpi(kpi: Kpi, alerts: Alert[]): DashboardStatus {
  const hasCritical = alerts.some((alert) => alert.level === "Critical" && alert.category === kpi.label);
  if (hasCritical) return "danger";
  return TONE_TO_STATUS[kpi.tone];
}

const SCM_MENUS = [
  { id: "demand", label: "수요 계획", caption: "수요 예측", tone: "purple" as const, href: "/demand" },
  { id: "supply", label: "공급 계획", caption: "공급 배분", tone: "blue" as const, href: "/supply" },
  { id: "purchase", label: "구매 관제", caption: "발주 추적", tone: "green" as const, href: "/purchase" },
  { id: "exceptions", label: "예외 관리", caption: "경보 대응", tone: "amber" as const, href: "/exceptions" },
  { id: "kpis", label: "KPI 분석", caption: "성과 추적", tone: "cyan" as const, href: "/kpis" },
  { id: "administration", label: "관리 설정", caption: "운영 설정", tone: "gray" as const, href: "/administration" },
];

function OverviewContent({ overview }: { overview: Overview }) {
  const maximum = Math.max(...overview.trend.flatMap((point) => [point.demand, point.plan, point.shipment]));

  // 전사 대시보드 룩앤필 통일 (2026-07-31). SSOT는 components/ax-dashboard.tsx.
  const dashboardKpis: DashboardKpi[] = overview.kpis.map((kpi) => ({
    id: kpi.key,
    title: kpi.label,
    value: kpi.value,
    status: statusForKpi(kpi, overview.alerts),
    trend: "flat",
    trendLabel: kpi.description,
  }));

  return <>
    <DashboardSection title="주요 KPI" hint={`갱신 ${new Date(overview.generatedAt).toLocaleTimeString("ko-KR")}`}>
      <DashboardKpiGrid items={dashboardKpis} />
    </DashboardSection>
    <DashboardSection title="메뉴">
      <DashboardMenuGrid items={SCM_MENUS} />
    </DashboardSection>
    <div className="dashboard-grid">
      <article className="panel trend-panel"><div className="panel-title"><h2>수요·공급 실행 추이</h2><span>최근 12일</span></div><div className="trend-bars">{overview.trend.map((point) => <div className="trend-day" key={point.date}><div className="bar-set"><i className="demand" style={{ height: `${(point.demand / maximum) * 100}%` }} /><i className="plan" style={{ height: `${(point.plan / maximum) * 100}%` }} /><i className="shipment" style={{ height: `${(point.shipment / maximum) * 100}%` }} /></div><small>{point.date.slice(5)}</small></div>)}</div><div className="legend"><span><i className="demand" />주문</span><span><i className="plan" />계획</span><span><i className="shipment" />출하</span></div></article>
      <article className="panel"><div className="panel-title"><h2>우선 대응 경보</h2><span>{overview.alerts.length}건</span></div><div className="alert-list">{overview.alerts.map((alert) => <div className={`alert ${alert.level.toLowerCase()}`} key={`${alert.level}-${alert.message}`}><b>{alert.level}</b><div><strong>{alert.message}</strong><span>{alert.action}</span><small>{alert.category} · 담당 {alert.owner}</small></div></div>)}</div></article>
    </div>
    <p className="source-note">조회 원본 {overview.source} · 화면은 SCM API만 호출하며 Streamlit에 직접 의존하지 않습니다.</p>
  </>;
}
