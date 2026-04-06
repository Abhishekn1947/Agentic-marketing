export interface KPIs {
  total_spend: number;
  total_revenue: number;
  roas: number;
  avg_cpa: number;
  avg_aov: number;
  days: number;
}

export interface RevenueDataPoint {
  date: string;
  revenue: number;
  spend: number;
}

export interface Campaign {
  id: number;
  platform: string;
  campaign_name: string;
  type: string;
  status: string;
  daily_budget: number;
  total_spend: number;
  total_revenue: number;
  roas: number;
  cpa: number;
  conversions: number;
  start_date: string;
  end_date: string | null;
  target_audience: string;
}

export interface ChannelSummary {
  channel: string;
  spend: number;
  revenue: number;
  roas: number;
  cpa: number;
  orders: number;
  new_customers: number;
  returning_customers: number;
}

export interface FunnelStep {
  step: string;
  count: number;
  dropoff_pct: number;
}

export interface CustomerSegment {
  segment: string;
  count: number;
  avg_ltv: number;
  avg_orders: number;
  avg_aov: number;
}

export interface ChatMessage {
  role: 'user' | 'agent';
  content: string;
  agent_used?: string;
  tools_called?: string[];
  timestamp: Date;
}

export interface Recommendation {
  id: number;
  agent: string;
  title: string;
  description: string;
  impact: string;
  status: string;
}

export interface AgentActivity {
  type: string;
  agent?: string;
  detail: string;
  tools?: string[];
  timestamp: string;
}

export interface ChatResponse {
  response: string;
  agent_used: string;
  tools_called: string[];
}

export type TimeseriesPoint = RevenueDataPoint;
