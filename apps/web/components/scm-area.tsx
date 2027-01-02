"use client";
// SCM 이식 도메인 화면을 API 읽기 모델로 표시한다.
import { useEffect, useState } from "react";
import { GuideMenu } from "./GuideMenu";

type Kpi = { key: string; label: string; value: string; tone: "good" | "warning" | "neutral"; description: string };
type Alert = { level: "Critical" | "Warning" | "Info"; category: string; message: string; action: string; owner: string; priorityScore: number };
type Section = { title: string; description: string; columns: string[]; rows: string[][] };
type ViewModel = { key: string; title: string; description: string; kpis: Kpi[]; sections: Section[]; alerts: Alert[]; note: string };

const apiBaseUrl = process.env.NEXT_PUBLIC_SCM_API_URL ?? "http://localhost:4090/api/v1";
const menu = [["/", "운영 개요"], ["/demand", "수요 계획"], ["/supply", "공급 계획"], ["/purchase", "구매 관제"], ["/exceptions", "예외 관리"], ["/kpis", "KPI 분석"], ["/administration", "관리 설정"]] as const;
const areaTitle: Record<string, string> = { demand: "수요 계획", supply: "공급 계획", purchase: "구매 관제", exceptions: "예외 관리", kpis: "KPI 분석", administration: "관리 설정" };

export function ScmArea({ area }: { area: string }) {
  const [view, setView] = useState<ViewModel | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    fetch(`${apiBaseUrl}/scm/views/${area}`, { signal: controller.signal, cache: "no-store" })
      .then(async (response) => {
        if (!response.ok) throw new Error("SCM 화면 데이터를 불러올 수 없습니다.");
        return response.json() as Promise<ViewModel>;
      })
      .then(setView)
      .catch((reason: unknown) => {
        if (reason instanceof DOMException && reason.name === "AbortError") return;
        setError(reason instanceof Error ? reason.message : "SCM API 연결에 실패했습니다.");
      });
    return () => controller.abort();
  }, [area]);

  const sidebarTitle = areaTitle[area] ?? "운영 개요";

  return <main className="portal-shell">
    <header className="portal-header"><div className="portal-brand"><strong>AX-SCM</strong><span>SCM HQ</span></div><div className="portal-tools"><span className="portal-search">⌕ 수요, 공급, 구매, 예외 검색</span><GuideMenu /><span>● SCM 관리자</span></div></header>
    <nav className="portal-nav" aria-label="SCM 업무 메뉴"><a href="/" title="홈"><svg className="ax-ico" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M15 21v-8a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v8"/><path d="M3 10a2 2 0 0 1 .709-1.528l7-5.999a2 2 0 0 1 2.582 0l7 5.999A2 2 0 0 1 21 10v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/></svg></a><a href="/">☆ MY</a><span className="portal-nav-divider"></span>{menu.map(([href, label]) => <a className={href === `/${area}` ? "active" : ""} aria-current={href === `/${area}` ? "page" : undefined} href={href} key={href}>{label}</a>)}</nav>
    <div className="workspace">
      <aside className="sidebar"><div className="sidebar-title"><strong>{sidebarTitle}</strong><small>3개 그룹 · 8개 메뉴</small></div><section><h2>계획 운영</h2><a href="/">• 운영 개요</a><a href="/demand">• 수요 예측</a><a href="/supply">• 공급 계획</a></section><section><h2>관제·분석</h2><a href="/purchase">• 구매 관제</a><a href="/exceptions">• 예외 관리</a><a href="/kpis">• KPI 추적</a></section><section><h2>운영 관리</h2><a href="/administration">• 관리 설정</a><span>• 감사 이력</span></section></aside>
      <section className="content">
        {!view && !error ? <div className="loading-box">{area} 화면 데이터를 불러오는 중입니다.</div> : null}
        {error ? <div className="error-box">{error}</div> : null}
        {view ? <AreaContent view={view} /> : null}
      </section>
    </div>
  </main>;
}

function AreaContent({ view }: { view: ViewModel }) {
  return <>
    <div className="page-heading"><div><p>SCM OPERATIONS</p><h1>{view.title}</h1><span>{view.description}</span></div><div className="api-status"><b>API 연결됨</b><small>SCM API 4090</small></div></div>
    <div className="kpi-grid compact">{view.kpis.map((kpi) => <article className={`kpi-card ${kpi.tone}`} key={kpi.key}><span>{kpi.label}</span><strong>{kpi.value}</strong><small>{kpi.description}</small></article>)}</div>
    <div className="section-stack">{view.sections.map((section) => <article className="panel data-panel" key={section.title}><div className="panel-title"><div><h2>{section.title}</h2><p>{section.description}</p></div><span>API 조회</span></div><div className="table-wrap"><table><thead><tr>{section.columns.map((column) => <th key={column}>{column}</th>)}</tr></thead><tbody>{section.rows.map((row, rowIndex) => <tr key={`${section.title}-${rowIndex}`}>{row.map((cell, cellIndex) => <td key={`${rowIndex}-${cellIndex}`}>{cell}</td>)}</tr>)}</tbody></table></div></article>)}</div>
    {view.alerts.length ? <article className="panel data-panel"><div className="panel-title"><h2>우선 대응 경보</h2><span>{view.alerts.length}건</span></div><div className="alert-list">{view.alerts.map((alert) => <div className={`alert ${alert.level.toLowerCase()}`} key={`${alert.level}-${alert.message}`}><b>{alert.level}</b><div><strong>{alert.message}</strong><span>{alert.action}</span><small>{alert.category} · 담당 {alert.owner}</small></div></div>)}</div></article> : null}
    <p className="source-note">{view.note}</p>
  </>;
}
