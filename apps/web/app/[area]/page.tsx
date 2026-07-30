// SCM 이식 도메인 화면의 동적 라우트를 제공한다.
import { notFound } from "next/navigation";
import { ScmArea } from "../../components/scm-area";

const areas = new Set(["demand", "supply", "purchase", "exceptions", "kpis", "administration"]);

export default async function AreaPage({ params }: { params: Promise<{ area: string }> }) {
  const { area } = await params;
  if (!areas.has(area)) notFound();
  return <ScmArea area={area} />;
}
