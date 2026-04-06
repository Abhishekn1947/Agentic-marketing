import { useEffect, useState, useMemo } from 'react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  Area,
  AreaChart,
} from 'recharts';
import {
  DollarSign,
  TrendingUp,
  Target,
  ShoppingCart,
  BarChart3,
  ArrowUpDown,
  ArrowUpRight,
  ArrowDownRight,
} from 'lucide-react';
import api from '../api/client';
import type {
  KPIs,
  RevenueDataPoint,
  ChannelSummary,
  Campaign,
} from '../types';

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function formatCurrency(value: number): string {
  if (value >= 1_000_000) return `$${(value / 1_000_000).toFixed(2)}M`;
  if (value >= 1_000) return `$${(value / 1_000).toFixed(1)}K`;
  return `$${value.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

function formatCompact(value: number): string {
  return `$${value.toLocaleString('en-US', { minimumFractionDigits: 0, maximumFractionDigits: 0 })}`;
}

function roasColor(roas: number): string {
  if (roas >= 3) return 'text-emerald-600';
  if (roas >= 2) return 'text-amber-600';
  return 'text-red-600';
}

function statusBadge(status: string) {
  const s = status.toLowerCase();
  const base = 'inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium';
  if (s === 'active') return <span className={`${base} bg-emerald-100 text-emerald-700`}>Active</span>;
  if (s === 'paused') return <span className={`${base} bg-amber-100 text-amber-700`}>Paused</span>;
  return <span className={`${base} bg-red-100 text-red-700`}>Ended</span>;
}

// ---------------------------------------------------------------------------
// Acronym Component
// ---------------------------------------------------------------------------

function Acronym({ short, full }: { short: string; full: string }) {
  return (
    <span className="acronym" title={full}>
      {short}
      <span className="acronym-tooltip">{full}</span>
    </span>
  );
}

// ---------------------------------------------------------------------------
// Trend Indicator
// ---------------------------------------------------------------------------

function TrendBadge({ value, direction }: { value: string; direction: 'up' | 'down' }) {
  const isUp = direction === 'up';
  return (
    <span className={`trend-indicator ${isUp ? 'trend-indicator--up' : 'trend-indicator--down'}`}>
      {isUp ? <ArrowUpRight size={12} /> : <ArrowDownRight size={12} />}
      {value}
    </span>
  );
}

// ---------------------------------------------------------------------------
// KPI Card
// ---------------------------------------------------------------------------

interface KPICardProps {
  label: React.ReactNode;
  value: string;
  icon: React.ReactNode;
  subtext?: string;
  colorVariant: string;
  iconBg: string;
  iconColor: string;
  trend?: { value: string; direction: 'up' | 'down' };
}

function KPICard({ label, value, icon, subtext, colorVariant, iconBg, iconColor, trend }: KPICardProps) {
  return (
    <div className={`kpi-card ${colorVariant} fade-in`}>
      <div className="flex items-start gap-4">
        <div className={`p-3 rounded-lg ${iconBg} ${iconColor} shrink-0`}>
          {icon}
        </div>
        <div className="flex-1 min-w-0">
          <p className="metric-label">{label}</p>
          <div className="flex items-baseline gap-2 mt-1">
            <p className="metric-value">{value}</p>
            {trend && <TrendBadge value={trend.value} direction={trend.direction} />}
          </div>
          {subtext && <p className="text-xs text-slate-400 mt-1">{subtext}</p>}
        </div>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Sort hook
// ---------------------------------------------------------------------------

type SortDir = 'asc' | 'desc';

function useSortable<T>(data: T[], defaultKey: keyof T, defaultDir: SortDir = 'desc') {
  const [sortKey, setSortKey] = useState<keyof T>(defaultKey);
  const [sortDir, setSortDir] = useState<SortDir>(defaultDir);

  const sorted = useMemo(() => {
    return [...data].sort((a, b) => {
      const aVal = a[sortKey];
      const bVal = b[sortKey];
      if (typeof aVal === 'number' && typeof bVal === 'number') {
        return sortDir === 'asc' ? aVal - bVal : bVal - aVal;
      }
      return sortDir === 'asc'
        ? String(aVal).localeCompare(String(bVal))
        : String(bVal).localeCompare(String(aVal));
    });
  }, [data, sortKey, sortDir]);

  function toggle(key: keyof T) {
    if (key === sortKey) {
      setSortDir((d) => (d === 'asc' ? 'desc' : 'asc'));
    } else {
      setSortKey(key);
      setSortDir('desc');
    }
  }

  return { sorted, sortKey, sortDir, toggle };
}

// ---------------------------------------------------------------------------
// Custom tooltip for charts
// ---------------------------------------------------------------------------

function ChartTooltip({ active, payload, label }: any) {
  if (!active || !payload?.length) return null;
  return (
    <div className="bg-white border border-slate-200 rounded-lg shadow-lg p-3 text-sm">
      <p className="font-medium text-slate-700 mb-1">{label}</p>
      {payload.map((entry: any) => (
        <p key={entry.name} style={{ color: entry.color }}>
          {entry.name}: {formatCompact(entry.value)}
        </p>
      ))}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Dashboard Page
// ---------------------------------------------------------------------------

export default function DashboardPage() {
  const [kpis, setKpis] = useState<KPIs | null>(null);
  const [revenue, setRevenue] = useState<RevenueDataPoint[]>([]);
  const [channels, setChannels] = useState<ChannelSummary[]>([]);
  const [campaigns, setCampaigns] = useState<Campaign[]>([]);
  const [funnel, setFunnel] = useState<{step: string; count: number; dropoff_pct: number}[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function fetchAll() {
      try {
        const [kpiRes, revRes, chanRes, campRes, funnelRes] = await Promise.all([
          api.get<KPIs>('/dashboard/kpis'),
          api.get<RevenueDataPoint[]>('/dashboard/revenue-timeseries'),
          api.get<ChannelSummary[]>('/channels/summary'),
          api.get<Campaign[]>('/campaigns'),
          api.get('/funnel/overview'),
        ]);
        setKpis(kpiRes.data);
        setRevenue(revRes.data);
        setChannels(chanRes.data);
        setCampaigns(campRes.data);
        setFunnel(funnelRes.data);
      } catch (err) {
        console.error('Failed to load dashboard data', err);
      } finally {
        setLoading(false);
      }
    }
    fetchAll();
  }, []);

  const sortedChannels = useMemo(
    () => [...channels].sort((a, b) => b.revenue - a.revenue),
    [channels],
  );

  const { sorted: sortedCampaigns, sortKey, sortDir: _sortDir, toggle } = useSortable<Campaign>(
    campaigns,
    'total_revenue',
  );

  // -----------------------------------------------------------------------
  // Loading state
  // -----------------------------------------------------------------------

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="loading-spinner" />
      </div>
    );
  }

  // -----------------------------------------------------------------------
  // Column header helper
  // -----------------------------------------------------------------------

  function SortHeader({ column, label }: { column: keyof Campaign; label: React.ReactNode }) {
    const isActive = sortKey === column;
    return (
      <th
        className="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider cursor-pointer select-none hover:text-slate-700"
        onClick={() => toggle(column)}
      >
        <span className="inline-flex items-center gap-1">
          {label}
          <ArrowUpDown
            size={12}
            className={isActive ? 'text-blue-600' : 'text-slate-300'}
          />
        </span>
      </th>
    );
  }

  // -----------------------------------------------------------------------
  // Render
  // -----------------------------------------------------------------------

  return (
    <div className="space-y-8">
      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        <KPICard
          label="Total Spend"
          value={kpis ? formatCurrency(kpis.total_spend) : '--'}
          icon={<DollarSign size={20} />}
          subtext={kpis ? `Last ${kpis.days} days` : undefined}
          colorVariant="kpi-card--blue"
          iconBg="bg-blue-50"
          iconColor="text-blue-600"
          trend={{ value: '+12.3%', direction: 'up' }}
        />
        <KPICard
          label="Total Revenue"
          value={kpis ? formatCurrency(kpis.total_revenue) : '--'}
          icon={<TrendingUp size={20} />}
          subtext={kpis ? `Last ${kpis.days} days` : undefined}
          colorVariant="kpi-card--emerald"
          iconBg="bg-emerald-50"
          iconColor="text-emerald-600"
          trend={{ value: '+18.7%', direction: 'up' }}
        />
        <KPICard
          label={<Acronym short="ROAS" full="Return on Ad Spend" />}
          value={kpis ? `${kpis.roas.toFixed(2)}x` : '--'}
          icon={<BarChart3 size={20} />}
          colorVariant="kpi-card--amber"
          iconBg="bg-amber-50"
          iconColor="text-amber-600"
          trend={{ value: '+5.2%', direction: 'up' }}
        />
        <KPICard
          label={<>Avg <Acronym short="CPA" full="Cost Per Acquisition" /></>}
          value={kpis ? formatCurrency(kpis.avg_cpa) : '--'}
          icon={<Target size={20} />}
          colorVariant="kpi-card--rose"
          iconBg="bg-rose-50"
          iconColor="text-rose-600"
          trend={{ value: '-3.1%', direction: 'down' }}
        />
        <KPICard
          label={<>Avg <Acronym short="AOV" full="Average Order Value" /></>}
          value={kpis ? formatCurrency(kpis.avg_aov) : '--'}
          icon={<ShoppingCart size={20} />}
          colorVariant="kpi-card--violet"
          iconBg="bg-violet-50"
          iconColor="text-violet-600"
          trend={{ value: '+2.8%', direction: 'up' }}
        />
      </div>

      {/* Charts row */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        {/* Revenue & Spend timeseries */}
        <div className="card slide-up">
          <h3 className="card-header text-sm !text-slate-700 mb-4">Revenue & Spend (30 days)</h3>
          <div className="chart-container">
            <ResponsiveContainer width="100%" height={300}>
              <AreaChart data={revenue}>
                <defs>
                  <linearGradient id="gradRevenue" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#3b82f6" stopOpacity={0.2} />
                    <stop offset="100%" stopColor="#3b82f6" stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="gradSpend" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#f97316" stopOpacity={0.2} />
                    <stop offset="100%" stopColor="#f97316" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis
                  dataKey="date"
                  tick={{ fontSize: 11, fill: '#94a3b8' }}
                  tickFormatter={(v: string) => v.slice(5)}
                />
                <YAxis
                  tick={{ fontSize: 11, fill: '#94a3b8' }}
                  tickFormatter={(v: number) => `$${(v / 1000).toFixed(0)}K`}
                />
                <Tooltip content={<ChartTooltip />} />
                <Legend
                  wrapperStyle={{ fontSize: 12, paddingTop: 8 }}
                />
                <Area
                  type="monotone"
                  dataKey="revenue"
                  stroke="#3b82f6"
                  strokeWidth={2}
                  fill="url(#gradRevenue)"
                  name="Revenue"
                />
                <Area
                  type="monotone"
                  dataKey="spend"
                  stroke="#f97316"
                  strokeWidth={2}
                  fill="url(#gradSpend)"
                  name="Spend"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
          <p className="data-source-label">
            Source: Google Ads API, Meta Marketing API, Klaviyo
          </p>
          <p className="text-[11px] text-slate-400 mt-1">
            Data: Channel Daily Summary | Updated: Real-time
          </p>
        </div>

        {/* Channel comparison */}
        <div className="card slide-up">
          <h3 className="card-header text-sm !text-slate-700 mb-4">Channel Performance</h3>
          <div className="chart-container">
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={sortedChannels}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis
                  dataKey="channel"
                  tick={{ fontSize: 11, fill: '#94a3b8' }}
                />
                <YAxis
                  tick={{ fontSize: 11, fill: '#94a3b8' }}
                  tickFormatter={(v: number) => `$${(v / 1000).toFixed(0)}K`}
                />
                <Tooltip content={<ChartTooltip />} />
                <Legend wrapperStyle={{ fontSize: 12, paddingTop: 8 }} />
                <Bar dataKey="spend" fill="#f97316" name="Spend" radius={[4, 4, 0, 0]} />
                <Bar dataKey="revenue" fill="#3b82f6" name="Revenue" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <p className="data-source-label">
            Source: Google Ads API, Meta Marketing API, Klaviyo
          </p>
          <p className="text-[11px] text-slate-400 mt-1">
            Data: Channel Daily Summary | Updated: Real-time
          </p>
        </div>
      </div>

      {/* Conversion Funnel (compact) */}
      {funnel.length > 0 && (
        <div className="card slide-up">
          <div className="flex items-center justify-between mb-4">
            <h3 className="card-header text-sm !text-slate-700">Conversion Funnel</h3>
            <span className="text-[10px] text-slate-400">
              Overall: {funnel.length >= 2 ? ((funnel[funnel.length-1].count / funnel[0].count) * 100).toFixed(1) : 0}% conversion
            </span>
          </div>
          <div className="flex items-end gap-1 h-32">
            {funnel.map((step, i) => {
              const maxCount = funnel[0].count;
              const heightPct = Math.max((step.count / maxCount) * 100, 8);
              const colors = ['#3b82f6', '#6366f1', '#8b5cf6', '#a855f7', '#22c55e'];
              const labels: Record<string,string> = { page_view: 'Views', product_view: 'Product', add_to_cart: 'Cart', begin_checkout: 'Checkout', purchase: 'Purchase' };
              return (
                <div key={step.step} className="flex-1 flex flex-col items-center gap-1">
                  <span className="text-[10px] font-bold text-slate-700">{step.count}</span>
                  <div
                    className="w-full rounded-t-lg transition-all duration-500 relative group"
                    style={{ height: `${heightPct}%`, backgroundColor: colors[i] || '#3b82f6' }}
                  >
                    {i > 0 && (
                      <span className="absolute -top-5 left-1/2 -translate-x-1/2 text-[8px] text-red-500 font-bold opacity-0 group-hover:opacity-100 transition-opacity">
                        -{step.dropoff_pct.toFixed(0)}%
                      </span>
                    )}
                  </div>
                  <span className="text-[9px] text-slate-500 font-medium">{labels[step.step] || step.step}</span>
                </div>
              );
            })}
          </div>
          <p className="data-source-label mt-3">Source: Customer Events (GA4 equivalent) · Hover bars for drop-off %</p>
        </div>
      )}

      {/* Campaign table */}
      <div className="card !p-0 overflow-hidden slide-up">
        <div className="px-6 py-4 border-b border-slate-100">
          <h3 className="card-header text-sm !text-slate-700">Campaign Performance</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 border-b border-slate-100">
              <tr>
                <SortHeader column="campaign_name" label="Campaign" />
                <SortHeader column="platform" label="Platform" />
                <SortHeader column="status" label="Status" />
                <SortHeader column="daily_budget" label="Budget" />
                <SortHeader column="total_spend" label="Spend (7d)" />
                <SortHeader column="total_revenue" label="Revenue (7d)" />
                <SortHeader column="roas" label={<Acronym short="ROAS" full="Return on Ad Spend" />} />
                <SortHeader column="cpa" label={<Acronym short="CPA" full="Cost Per Acquisition" />} />
                <SortHeader column="conversions" label="Conversions" />
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-50">
              {sortedCampaigns.map((c) => (
                <tr key={c.id} className="table-row hover:bg-slate-50 transition-colors">
                  <td className="px-4 py-3 font-medium text-slate-800 max-w-[200px] truncate">
                    {c.campaign_name}
                  </td>
                  <td className="px-4 py-3 text-slate-600">{c.platform}</td>
                  <td className="px-4 py-3">{statusBadge(c.status)}</td>
                  <td className="px-4 py-3 text-slate-600">{formatCurrency(c.daily_budget)}/d</td>
                  <td className="px-4 py-3 text-slate-600">{formatCurrency(c.total_spend)}</td>
                  <td className="px-4 py-3 font-medium text-slate-800">{formatCurrency(c.total_revenue)}</td>
                  <td className={`px-4 py-3 font-semibold ${roasColor(c.roas)}`}>
                    {c.roas.toFixed(2)}x
                  </td>
                  <td className="px-4 py-3 text-slate-600">{formatCurrency(c.cpa)}</td>
                  <td className="px-4 py-3 text-slate-600">{c.conversions.toLocaleString()}</td>
                </tr>
              ))}
              {sortedCampaigns.length === 0 && (
                <tr>
                  <td colSpan={9} className="px-4 py-8 text-center text-slate-400">
                    No campaign data available
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
