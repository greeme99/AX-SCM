# AX-SCM

AX-SCM은 수요·공급 계획, 재고·출하 KPI, 구매·조달 통제 및 공급망 리스크 관리를 제공하는 공급망관리(SCM) 시스템이다.

## 구성 및 스택

| 항목 | 구성 |
|---|---|
| Backend API | `services/` (Rust Multi-Crate: `scm-core`, `ax-scm-api`, `:4090`, `STD-ARC-10`) · 레거시 `apps/api` 보관 |
| Frontend Web | `apps/web` (Next.js · TypeScript, `:3009`, `STD-UI-10` `/guide` 3탭 적용) |
| Database | 중앙 PostgreSQL(`:15432`) `axedp` 내 전용 스키마 `scm` |
| Master Sync | MDM 품목(`scm.item_references`) 및 거래처(`scm.partner_references`) 실시간 이벤트 동기화 (`company_code = AX`) |

## 실행 및 검증

```bash
# 워크스페이스 빌드 및 테스트
pnpm install
pnpm -r build
pnpm -r typecheck
pnpm --filter @ax/scm-api test
```

> 레거시 Streamlit 프로토타입 관련 기록은 `DEPLOYMENT.md` 및 `Docs/`에 보존되어 있으며, 현재 표준 서비스는 `apps/api(:4090)`와 `apps/web(:3009)` 기준으로 운영한다.
