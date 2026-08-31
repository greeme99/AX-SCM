// Tailwind v4를 SCM 포털에 활성화한다 (2026-07-31 전사 대시보드 룩앤필 통일).
// 기존 globals.css의 커스텀 클래스는 그대로 두고, 공용 대시보드 컴포넌트가 쓰는 유틸리티만 추가한다.
const config = { plugins: { "@tailwindcss/postcss": {} } };
export default config;
