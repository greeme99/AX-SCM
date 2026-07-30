// SCM Next.js 포털의 문서 메타데이터와 전역 스타일을 구성한다.
import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "SCM Portal",
  description: "AX SCM 수요·공급계획 운영 포털",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="ko"><body>{children}</body></html>;
}
