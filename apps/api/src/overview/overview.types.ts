// SCM 운영 개요 API에서 공유하는 읽기 모델을 정의한다.
export type DailyRecord = {
  date: string;
  customerForecast: number;
  salesForecast: number;
  actualOrder: number;
  mpsPlan: number;
  mpsActual: number;
  shipments: number;
  inventory: number;
  onTime: boolean;
};

export type Kpi = {
  key: string;
  label: string;
  value: string;
  tone: "good" | "warning" | "neutral";
  description: string;
};

export type Alert = {
  level: "Critical" | "Warning" | "Info";
  category: string;
  message: string;
  action: string;
  owner: string;
  priorityScore: number;
};

export type ViewKey = "demand" | "supply" | "purchase" | "exceptions" | "kpis" | "administration";

export type ViewSection = {
  title: string;
  description: string;
  columns: string[];
  rows: string[][];
};

export type ViewModel = {
  key: ViewKey;
  title: string;
  description: string;
  kpis: Kpi[];
  sections: ViewSection[];
  alerts: Alert[];
  note: string;
};
