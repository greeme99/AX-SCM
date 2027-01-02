"use client";
// AX-SCM STD-UI-10 v2.0 사용자 가이드(E2E 시나리오·Playbook·사용설명서) 페이지를 렌더링한다.
import { GuideScreen, type GuideStore } from "../../components/GuideScreen";
import "../../components/guide-screen.css";
import { SCM_BOOKS, SCM_MANUAL, SCM_SCENARIOS } from "../../data/guide";

const apiBaseUrl = process.env.NEXT_PUBLIC_SCM_API_URL ?? "http://localhost:4090/api/v1";

const store: GuideStore = {
  async load() {
    try {
      const res = await fetch(`${apiBaseUrl}/scm/playbook-progress`, { cache: "no-store" });
      if (!res.ok) return {};
      const data = await res.json();
      return data?.cases ?? {};
    } catch {
      return {};
    }
  },
  async save(cases) {
    try {
      const res = await fetch(`${apiBaseUrl}/scm/playbook-progress`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ cases }),
      });
      return await res.json();
    } catch {
      return { ok: false };
    }
  },
};

export default function ScmGuidePage() {
  return (
    <GuideScreen
      brand="AX-SCM"
      badge="SCM HQ"
      mainName="AX-SCM"
      home="/"
      scenarios={SCM_SCENARIOS}
      books={SCM_BOOKS}
      manual={SCM_MANUAL}
      store={store}
      note="PostgreSQL(scm.playbook_progress)에 Playbook 체크 진행 상태가 저장됩니다."
    />
  );
}
