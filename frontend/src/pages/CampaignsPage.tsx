import { useEffect, useState, useMemo } from 'react';
import {
  BarChart, Bar, Cell, LineChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip as RTooltip, Legend, ResponsiveContainer, RadarChart,
  PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar,
} from 'recharts';
import { ArrowUpDown, X, GitCompare } from 'lucide-react';
import api from '../api/client';
import type { Campaign } from '../types';

// ── Helpers ──

function fmt(v: number): string {
  if (v >= 1_000_000) return `$${(v / 1_000_000).toFixed(2)}M`;
  if (v >= 1_000) return `$${(v / 1_000).toFixed(1)}K`;
  return `$${v.toFixed(2)}`;
}

function roasColor(r: number) {
  return r >= 3 ? 'text-emerald-600' : r >= 2 ? 'text-amber-600' : 'text-red-600';
}

function statusBadge(s: string) {
  const base = 'inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium';
  if (s === 'active') return <span className={`${base} bg-emerald-100 text-emerald-700`}>Active</span>;
  if (s === 'paused') return <span className={`${base} bg-amber-100 text-amber-700`}>Paused</span>;
  return <span className={`${base} bg-slate-100 text-slate-500`}>Ended</span>;
}

function platformBadge(p: string) {
  const map: Record<string, { icon: string; bg: string; text: string }> = {
    google:    { icon: '🔍', bg: 'bg-blue-50',    text: 'text-blue-700' },
    meta:      { icon: '📘', bg: 'bg-indigo-50',  text: 'text-indigo-700' },
    email:     { icon: '✉️', bg: 'bg-emerald-50', text: 'text-emerald-700' },
    affiliate: { icon: '🤝', bg: 'bg-orange-50',  text: 'text-orange-700' },
    direct:    { icon: '🌐', bg: 'bg-slate-50',   text: 'text-slate-600' },
  };
  const m = map[p] || map.direct;
  return (
    <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium ${m.bg} ${m.text}`}>
      {m.icon} {p}
    </span>
  );
}

// ── Acronym tooltip (inline, no CSS overflow issues) ──

function Tip({ label, full }: { label: string; full: string }) {
  return (
    <span className="relative group cursor-help" style={{ borderBottom: '1px dashed #94a3b8' }}>
      {label}
      <span className="pointer-events-none absolute bottom-full left-1/2 -translate-x-1/2 mb-2 px-2.5 py-1 rounded-md bg-slate-800 text-white text-[10px] font-medium whitespace-nowrap opacity-0 group-hover:opacity-100 transition-opacity z-[100] shadow-lg">
        {full}
        <span className="absolute top-full left-1/2 -translate-x-1/2 border-4 border-transparent border-t-slate-800" />
      </span>
    </span>
  );
}

// ── Sort hook ──

type SortDir = 'asc' | 'desc';
function useSortable<T>(data: T[], key: keyof T, dir: SortDir = 'desc') {
  const [sortKey, setSortKey] = useState<keyof T>(key);
  const [sortDir, setSortDir] = useState<SortDir>(dir);
  const sorted = useMemo(() => [...data].sort((a, b) => {
    const av = a[sortKey], bv = b[sortKey];
    const cmp = typeof av === 'number' && typeof bv === 'number'
      ? av - bv : String(av).localeCompare(String(bv));
    return sortDir === 'asc' ? cmp : -cmp;
  }), [data, sortKey, sortDir]);
  function toggle(k: keyof T) {
    k === sortKey ? setSortDir(d => d === 'asc' ? 'desc' : 'asc') : (setSortKey(k), setSortDir('desc'));
  }
  return { sorted, sortKey, sortDir, toggle };
}

// ── Full campaign detail with multiple insight charts ──

interface FullMetric {
  date: string; impressions: number; clicks: number; ctr: number; cpc: number;
  spend: number; conversions: number; revenue: number; roas: number;
  cpa: number; aov: number; cart_adds: number; checkout_starts: number;
}
interface Creative {
  id: number; creative_name: string; format: string; headline: string; status: string; created_date: string;
}

function CampaignDetail({ campaign, onClose }: { campaign: Campaign; onClose: () => void }) {
  const [metrics, setMetrics] = useState<FullMetric[]>([]);
  const [creatives, setCreatives] = useState<Creative[]>([]);
  const [loading, setLoading] = useState(true);
  const [tab, setTab] = useState<'revenue' | 'efficiency' | 'traffic' | 'funnel'>('revenue');

  useEffect(() => {
    let cancelled = false;
    api.get(`/campaigns/${campaign.id}`).then(res => {
      if (!cancelled) {
        setMetrics(res.data.daily_metrics || []);
        setCreatives(res.data.creatives || []);
      }
    }).catch(() => {}).finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [campaign]);

  // Computed insights
  const totals = useMemo(() => {
    if (!metrics.length) return null;
    const s = metrics.reduce((a, m) => ({
      spend: a.spend + m.spend, revenue: a.revenue + m.revenue,
      clicks: a.clicks + m.clicks, impressions: a.impressions + m.impressions,
      conversions: a.conversions + m.conversions, cart_adds: a.cart_adds + m.cart_adds,
      checkout_starts: a.checkout_starts + m.checkout_starts,
    }), { spend: 0, revenue: 0, clicks: 0, impressions: 0, conversions: 0, cart_adds: 0, checkout_starts: 0 });
    return {
      ...s,
      roas: s.spend > 0 ? s.revenue / s.spend : 0,
      cpa: s.conversions > 0 ? s.spend / s.conversions : 0,
      ctr: s.impressions > 0 ? (s.clicks / s.impressions) * 100 : 0,
      cpc: s.clicks > 0 ? s.spend / s.clicks : 0,
      aov: s.conversions > 0 ? s.revenue / s.conversions : 0,
      cartToPurchase: s.cart_adds > 0 ? (s.conversions / s.cart_adds) * 100 : 0,
    };
  }, [metrics]);

  const TABS = [
    { key: 'revenue' as const, label: 'Revenue & Spend' },
    { key: 'efficiency' as const, label: 'ROAS & CPA' },
    { key: 'traffic' as const, label: 'Traffic & CTR' },
    { key: 'funnel' as const, label: 'Funnel' },
  ];

  return (
    <div className="card !p-0 overflow-hidden slide-up">
      {/* Header */}
      <div className="flex items-center justify-between px-6 py-4 border-b border-slate-100 bg-gradient-to-r from-slate-50 to-white">
        <div>
          <div className="flex items-center gap-2">
            {platformBadge(campaign.platform)}
            <h3 className="text-base font-semibold text-slate-800">{campaign.campaign_name}</h3>
            {statusBadge(campaign.status)}
          </div>
          <p className="text-xs text-slate-400 mt-1">{campaign.type} · {campaign.target_audience} · {metrics.length} days of data</p>
        </div>
        <button onClick={onClose} className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-400"><X size={18} /></button>
      </div>

      {loading ? (
        <div className="flex items-center justify-center h-64"><div className="loading-spinner" /></div>
      ) : (
        <>
          {/* KPI row */}
          {totals && (
            <div className="grid grid-cols-3 sm:grid-cols-6 gap-3 px-6 py-4 border-b border-slate-50 bg-slate-50/50">
              <div><p className="text-[9px] uppercase font-bold text-slate-400">Spend</p><p className="text-sm font-bold text-slate-800">{fmt(totals.spend)}</p></div>
              <div><p className="text-[9px] uppercase font-bold text-slate-400">Revenue</p><p className="text-sm font-bold text-blue-600">{fmt(totals.revenue)}</p></div>
              <div><p className="text-[9px] uppercase font-bold text-slate-400"><Tip label="ROAS" full="Return on Ad Spend" /></p><p className={`text-sm font-bold ${roasColor(totals.roas)}`}>{totals.roas.toFixed(2)}x</p></div>
              <div><p className="text-[9px] uppercase font-bold text-slate-400"><Tip label="CPA" full="Cost Per Acquisition" /></p><p className="text-sm font-bold text-slate-800">{fmt(totals.cpa)}</p></div>
              <div><p className="text-[9px] uppercase font-bold text-slate-400"><Tip label="CTR" full="Click-Through Rate" /></p><p className="text-sm font-bold text-slate-800">{totals.ctr.toFixed(2)}%</p></div>
              <div><p className="text-[9px] uppercase font-bold text-slate-400"><Tip label="AOV" full="Average Order Value" /></p><p className="text-sm font-bold text-slate-800">{fmt(totals.aov)}</p></div>
            </div>
          )}

          {/* Chart tabs */}
          <div className="px-6 pt-4 flex gap-1 border-b border-slate-100">
            {TABS.map(t => (
              <button key={t.key} onClick={() => setTab(t.key)}
                className={`px-3 py-2 text-xs font-medium rounded-t-lg transition-colors ${
                  tab === t.key ? 'bg-white border border-b-0 border-slate-200 text-indigo-600' : 'text-slate-400 hover:text-slate-600'
                }`}>
                {t.label}
              </button>
            ))}
          </div>

          {/* Charts */}
          <div className="px-6 py-4">
            <ResponsiveContainer width="100%" height={280}>
              {tab === 'revenue' ? (
                <BarChart data={metrics} barGap={0}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="date" tick={{ fontSize: 9, fill: '#94a3b8' }} tickFormatter={(v: string) => v.slice(5)} />
                  <YAxis tick={{ fontSize: 9, fill: '#94a3b8' }} tickFormatter={(v: number) => v >= 1000 ? `$${(v/1000).toFixed(0)}K` : `$${v}`} />
                  <RTooltip contentStyle={{ fontSize: '10px', borderRadius: '8px' }} />
                  <Legend wrapperStyle={{ fontSize: 10 }} />
                  <Bar dataKey="spend" fill="#f97316" name="Spend" radius={[2, 2, 0, 0]} />
                  <Bar dataKey="revenue" fill="#3b82f6" name="Revenue" radius={[2, 2, 0, 0]} />
                </BarChart>
              ) : tab === 'efficiency' ? (
                <LineChart data={metrics}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="date" tick={{ fontSize: 9, fill: '#94a3b8' }} tickFormatter={(v: string) => v.slice(5)} />
                  <YAxis yAxisId="roas" tick={{ fontSize: 9, fill: '#94a3b8' }} tickFormatter={(v: number) => `${v}x`} />
                  <YAxis yAxisId="cpa" orientation="right" tick={{ fontSize: 9, fill: '#94a3b8' }} tickFormatter={(v: number) => `$${v}`} />
                  <RTooltip contentStyle={{ fontSize: '10px', borderRadius: '8px' }} />
                  <Legend wrapperStyle={{ fontSize: 10 }} />
                  <Line yAxisId="roas" type="monotone" dataKey="roas" stroke="#10b981" strokeWidth={2} dot={false} name="ROAS" />
                  <Line yAxisId="cpa" type="monotone" dataKey="cpa" stroke="#ef4444" strokeWidth={2} dot={false} name="CPA ($)" />
                  <Line yAxisId="roas" type="monotone" dataKey="aov" stroke="#8b5cf6" strokeWidth={1.5} strokeDasharray="4 2" dot={false} name="AOV ($)" />
                </LineChart>
              ) : tab === 'traffic' ? (
                <LineChart data={metrics}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="date" tick={{ fontSize: 9, fill: '#94a3b8' }} tickFormatter={(v: string) => v.slice(5)} />
                  <YAxis yAxisId="vol" tick={{ fontSize: 9, fill: '#94a3b8' }} tickFormatter={(v: number) => v >= 1000 ? `${(v/1000).toFixed(0)}K` : `${v}`} />
                  <YAxis yAxisId="rate" orientation="right" tick={{ fontSize: 9, fill: '#94a3b8' }} tickFormatter={(v: number) => `${v}%`} />
                  <RTooltip contentStyle={{ fontSize: '10px', borderRadius: '8px' }} />
                  <Legend wrapperStyle={{ fontSize: 10 }} />
                  <Bar yAxisId="vol" dataKey="impressions" fill="#dbeafe" name="Impressions" radius={[2, 2, 0, 0]} />
                  <Bar yAxisId="vol" dataKey="clicks" fill="#3b82f6" name="Clicks" radius={[2, 2, 0, 0]} />
                  <Line yAxisId="rate" type="monotone" dataKey="ctr" stroke="#f59e0b" strokeWidth={2} dot={false} name="CTR (%)" />
                </LineChart>
              ) : (
                <BarChart data={metrics}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="date" tick={{ fontSize: 9, fill: '#94a3b8' }} tickFormatter={(v: string) => v.slice(5)} />
                  <YAxis tick={{ fontSize: 9, fill: '#94a3b8' }} />
                  <RTooltip contentStyle={{ fontSize: '10px', borderRadius: '8px' }} />
                  <Legend wrapperStyle={{ fontSize: 10 }} />
                  <Bar dataKey="cart_adds" fill="#8b5cf6" name="Cart Adds" radius={[2, 2, 0, 0]} />
                  <Bar dataKey="checkout_starts" fill="#6366f1" name="Checkout Starts" radius={[2, 2, 0, 0]} />
                  <Bar dataKey="conversions" fill="#22c55e" name="Purchases" radius={[2, 2, 0, 0]} />
                </BarChart>
              )}
            </ResponsiveContainer>
            <p className="data-source-label mt-2">Source: {campaign.platform === 'google' ? 'Google Ads API' : campaign.platform === 'meta' ? 'Meta Marketing API' : campaign.platform + ' API'} · {metrics.length} days</p>
          </div>

          {/* Mini funnel for this campaign */}
          {totals && totals.cart_adds > 0 && (
            <div className="px-6 pb-4">
              <h4 className="text-xs font-semibold text-slate-600 mb-2">Campaign Conversion Funnel</h4>
              <div className="flex items-center gap-2">
                {[
                  { label: 'Impressions', val: totals.impressions, color: '#94a3b8' },
                  { label: 'Clicks', val: totals.clicks, color: '#3b82f6' },
                  { label: 'Cart Adds', val: totals.cart_adds, color: '#8b5cf6' },
                  { label: 'Checkout', val: totals.checkout_starts, color: '#6366f1' },
                  { label: 'Purchase', val: totals.conversions, color: '#22c55e' },
                ].map((step, i, arr) => {
                  const pct = i > 0 && arr[i - 1].val > 0 ? ((step.val / arr[i - 1].val) * 100).toFixed(1) : null;
                  return (
                    <div key={step.label} className="flex items-center gap-2 flex-1">
                      <div className="flex-1 text-center">
                        <p className="text-[10px] text-slate-400">{step.label}</p>
                        <p className="text-sm font-bold" style={{ color: step.color }}>{step.val.toLocaleString()}</p>
                        {pct && <p className="text-[9px] text-slate-400">{pct}%</p>}
                      </div>
                      {i < arr.length - 1 && <span className="text-slate-300 text-xs">→</span>}
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {/* Creatives */}
          {creatives.length > 0 && (
            <div className="px-6 pb-5 border-t border-slate-100 pt-4">
              <h4 className="text-xs font-semibold text-slate-600 mb-2">Ad Creatives ({creatives.length})</h4>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                {creatives.map(c => (
                  <div key={c.id} className="border border-slate-200 rounded-lg p-3 hover:border-indigo-200 transition-colors">
                    <div className="flex items-center gap-2 mb-1">
                      <span className={`text-[9px] font-bold uppercase px-1.5 py-0.5 rounded ${c.status === 'active' ? 'bg-emerald-100 text-emerald-700' : 'bg-slate-100 text-slate-500'}`}>{c.status}</span>
                      <span className="text-[9px] text-slate-400 bg-slate-50 px-1.5 py-0.5 rounded">{c.format}</span>
                    </div>
                    <p className="text-xs font-semibold text-slate-700">{c.creative_name}</p>
                    {c.headline && <p className="text-[10px] text-slate-500 mt-0.5 italic">"{c.headline}"</p>}
                    <p className="text-[9px] text-slate-400 mt-1">Created: {c.created_date}</p>
                  </div>
                ))}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}

// ── Compare panel ──

function ComparePanel({ campaigns, onClose }: { campaigns: Campaign[]; onClose: () => void }) {
  const COLORS = ['#3b82f6', '#8b5cf6', '#f59e0b', '#10b981', '#ef4444'];

  const barData = campaigns.map(c => ({
    name: c.campaign_name.length > 20 ? c.campaign_name.slice(0, 18) + '…' : c.campaign_name,
    spend: c.total_spend,
    revenue: c.total_revenue,
    conversions: c.conversions,
  }));

  const radarData = [
    { metric: 'ROAS', ...Object.fromEntries(campaigns.map((c, i) => [`c${i}`, Math.min(c.roas, 10)])) },
    { metric: 'Conv.', ...Object.fromEntries(campaigns.map((c, i) => [`c${i}`, Math.min(c.conversions / 100, 50)])) },
    { metric: 'Revenue', ...Object.fromEntries(campaigns.map((c, i) => [`c${i}`, c.total_revenue / 1000])) },
    { metric: 'Efficiency', ...Object.fromEntries(campaigns.map((c, i) => [`c${i}`, c.cpa > 0 ? Math.min(100 / c.cpa, 20) : 0])) },
  ];

  return (
    <div className="card !p-0 overflow-hidden slide-up">
      <div className="flex items-center justify-between px-6 py-4 border-b border-slate-100 bg-gradient-to-r from-indigo-50 to-white">
        <div className="flex items-center gap-2">
          <GitCompare size={18} className="text-indigo-600" />
          <h3 className="text-base font-semibold text-slate-800">Campaign Comparison ({campaigns.length})</h3>
        </div>
        <button onClick={onClose} className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-400"><X size={18} /></button>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6 p-6">
        {/* Spend vs Revenue bar chart */}
        <div>
          <h4 className="text-sm font-semibold text-slate-600 mb-3">Spend vs Revenue</h4>
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={barData} layout="vertical">
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis type="number" tick={{ fontSize: 10, fill: '#94a3b8' }} tickFormatter={(v: number) => v >= 1000 ? `$${(v/1000).toFixed(0)}K` : `$${v}`} />
              <YAxis type="category" dataKey="name" width={140} tick={{ fontSize: 10, fill: '#64748b' }} />
              <RTooltip contentStyle={{ fontSize: '11px', borderRadius: '8px' }} />
              <Legend wrapperStyle={{ fontSize: 11 }} />
              <Bar dataKey="spend" fill="#f97316" name="Spend" radius={[0, 4, 4, 0]} />
              <Bar dataKey="revenue" fill="#3b82f6" name="Revenue" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Radar chart */}
        <div>
          <h4 className="text-sm font-semibold text-slate-600 mb-3">Performance Radar</h4>
          <ResponsiveContainer width="100%" height={280}>
            <RadarChart data={radarData}>
              <PolarGrid stroke="#e2e8f0" />
              <PolarAngleAxis dataKey="metric" tick={{ fontSize: 11, fill: '#64748b' }} />
              <PolarRadiusAxis tick={{ fontSize: 9, fill: '#94a3b8' }} />
              {campaigns.map((c, i) => (
                <Radar key={c.id} name={c.campaign_name.slice(0, 20)} dataKey={`c${i}`}
                  stroke={COLORS[i % COLORS.length]} fill={COLORS[i % COLORS.length]} fillOpacity={0.15} strokeWidth={2} />
              ))}
              <Legend wrapperStyle={{ fontSize: 10 }} />
            </RadarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Comparison table */}
      <div className="px-6 pb-6">
        <h4 className="text-sm font-semibold text-slate-600 mb-3">Side-by-Side Metrics</h4>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-slate-50">
              <tr>
                <th className="px-3 py-2 text-left text-xs font-semibold text-slate-500">Metric</th>
                {campaigns.map((c, i) => (
                  <th key={c.id} className="px-3 py-2 text-right text-xs font-semibold" style={{ color: COLORS[i % COLORS.length] }}>
                    {c.campaign_name.slice(0, 25)}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-50">
              {[
                { label: 'Platform', fn: (c: Campaign) => c.platform },
                { label: 'Status', fn: (c: Campaign) => c.status },
                { label: 'Daily Budget', fn: (c: Campaign) => fmt(c.daily_budget) },
                { label: 'Total Spend', fn: (c: Campaign) => fmt(c.total_spend) },
                { label: 'Total Revenue', fn: (c: Campaign) => fmt(c.total_revenue) },
                { label: 'ROAS', fn: (c: Campaign) => `${c.roas.toFixed(2)}x` },
                { label: 'CPA', fn: (c: Campaign) => fmt(c.cpa) },
                { label: 'Conversions', fn: (c: Campaign) => c.conversions.toLocaleString() },
              ].map(row => (
                <tr key={row.label} className="hover:bg-slate-50">
                  <td className="px-3 py-2 font-medium text-slate-600">{row.label}</td>
                  {campaigns.map(c => (
                    <td key={c.id} className="px-3 py-2 text-right text-slate-700">{row.fn(c)}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

// ── Main page ──

export default function CampaignsPage() {
  const [campaigns, setCampaigns] = useState<Campaign[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [compareIds, setCompareIds] = useState<Set<number>>(new Set());
  const [compareMode, setCompareMode] = useState(false);
  const [filterPlatform, setFilterPlatform] = useState('all');
  const [filterStatus, setFilterStatus] = useState('all');
  const [search, setSearch] = useState('');

  useEffect(() => {
    api.get<Campaign[]>('/campaigns').then(r => setCampaigns(r.data)).catch(console.error).finally(() => setLoading(false));
  }, []);

  const platforms = useMemo(() => Array.from(new Set(campaigns.map(c => c.platform))).sort(), [campaigns]);
  const statuses = useMemo(() => Array.from(new Set(campaigns.map(c => c.status))).sort(), [campaigns]);

  const filtered = useMemo(() => campaigns.filter(c => {
    if (filterPlatform !== 'all' && c.platform !== filterPlatform) return false;
    if (filterStatus !== 'all' && c.status !== filterStatus) return false;
    if (search && !c.campaign_name.toLowerCase().includes(search.toLowerCase())) return false;
    return true;
  }), [campaigns, filterPlatform, filterStatus, search]);

  const { sorted, sortKey, toggle } = useSortable<Campaign>(filtered, 'total_revenue');
  const [page, setPage] = useState(0);
  const PAGE_SIZE = 8;

  const selectedCampaign = useMemo(() => campaigns.find(c => c.id === selectedId) ?? null, [campaigns, selectedId]);
  const compareCampaigns = useMemo(() => campaigns.filter(c => compareIds.has(c.id)), [campaigns, compareIds]);

  const summary = useMemo(() => ({
    total: filtered.length,
    active: filtered.filter(c => c.status === 'active').length,
    totalSpend: filtered.reduce((s, c) => s + c.total_spend, 0),
    totalRevenue: filtered.reduce((s, c) => s + c.total_revenue, 0),
    avgRoas: filtered.length > 0 ? filtered.reduce((s, c) => s + c.total_revenue, 0) / Math.max(filtered.reduce((s, c) => s + c.total_spend, 0), 1) : 0,
  }), [filtered]);

  const totalPages = Math.ceil(sorted.length / PAGE_SIZE);
  const paginatedCampaigns = useMemo(() => sorted.slice(page * PAGE_SIZE, (page + 1) * PAGE_SIZE), [sorted, page]);

  // Reset page when filters change
  useEffect(() => { setPage(0); }, [filterPlatform, filterStatus, search]);

  // Chart data: spend vs revenue (top 10)
  const chartData = useMemo(() =>
    [...filtered].sort((a, b) => b.total_revenue - a.total_revenue).slice(0, 10).map(c => ({
      name: c.campaign_name.length > 18 ? c.campaign_name.slice(0, 16) + '…' : c.campaign_name,
      spend: c.total_spend,
      revenue: c.total_revenue,
    }))
  , [filtered]);

  // ROAS comparison chart data
  const roasChartData = useMemo(() =>
    [...filtered].filter(c => c.total_spend > 0).sort((a, b) => b.roas - a.roas).slice(0, 10).map(c => ({
      name: c.campaign_name.length > 18 ? c.campaign_name.slice(0, 16) + '…' : c.campaign_name,
      roas: c.roas,
      cpa: c.cpa,
      platform: c.platform,
    }))
  , [filtered]);

  function toggleCompare(id: number) {
    setCompareIds(prev => {
      const next = new Set(prev);
      next.has(id) ? next.delete(id) : next.add(id);
      return next;
    });
  }

  if (loading) {
    return <div className="flex items-center justify-center h-64"><div className="loading-spinner" /></div>;
  }

  function SortHeader({ col, children }: { col: keyof Campaign; children: React.ReactNode }) {
    const active = sortKey === col;
    return (
      <th className="px-3 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider cursor-pointer select-none hover:text-slate-700 whitespace-nowrap"
        onClick={() => toggle(col)}>
        <span className="inline-flex items-center gap-1">
          {children}
          <ArrowUpDown size={11} className={active ? 'text-blue-600' : 'text-slate-300'} />
        </span>
      </th>
    );
  }

  return (
    <div className="space-y-6">
      {/* Summary KPIs */}
      <div className="grid grid-cols-2 sm:grid-cols-5 gap-4">
        <div className="kpi-card kpi-card--blue fade-in">
          <p className="metric-label">Campaigns</p>
          <p className="metric-value !text-2xl">{summary.total}</p>
          <p className="text-[10px] text-slate-400">{summary.active} active</p>
        </div>
        <div className="kpi-card kpi-card--rose fade-in">
          <p className="metric-label">Total Spend</p>
          <p className="metric-value !text-2xl">{fmt(summary.totalSpend)}</p>
          <p className="text-[10px] text-slate-400">Last 7 days</p>
        </div>
        <div className="kpi-card kpi-card--emerald fade-in">
          <p className="metric-label">Total Revenue</p>
          <p className="metric-value !text-2xl !text-emerald-600">{fmt(summary.totalRevenue)}</p>
        </div>
        <div className="kpi-card kpi-card--amber fade-in">
          <p className="metric-label"><Tip label="Blended ROAS" full="Return on Ad Spend — Revenue / Spend across all campaigns" /></p>
          <p className={`metric-value !text-2xl ${roasColor(summary.avgRoas)}`}>{summary.avgRoas.toFixed(2)}x</p>
        </div>
        <div className="kpi-card kpi-card--violet fade-in">
          <p className="metric-label">Avg <Tip label="CPA" full="Cost Per Acquisition — Spend / Conversions" /></p>
          <p className="metric-value !text-2xl">{fmt(summary.totalSpend / Math.max(filtered.reduce((s, c) => s + c.conversions, 0), 1))}</p>
        </div>
      </div>

      {/* Two charts side by side */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
        {/* Spend vs Revenue */}
        <div className="card slide-up">
          <h3 className="card-header !text-sm !text-slate-700 mb-3">Spend vs Revenue (Top 10)</h3>
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={chartData} layout="vertical" barGap={0}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis type="number" tick={{ fontSize: 9, fill: '#94a3b8' }} tickFormatter={(v: number) => v >= 1000 ? `$${(v/1000).toFixed(0)}K` : `$${v}`} />
              <YAxis type="category" dataKey="name" width={130} tick={{ fontSize: 9, fill: '#64748b' }} />
              <RTooltip contentStyle={{ fontSize: '10px', borderRadius: '8px' }} />
              <Legend wrapperStyle={{ fontSize: 10 }} />
              <Bar dataKey="spend" fill="#f97316" name="Spend" radius={[0, 3, 3, 0]} barSize={12} />
              <Bar dataKey="revenue" fill="#3b82f6" name="Revenue" radius={[0, 3, 3, 0]} barSize={12} />
            </BarChart>
          </ResponsiveContainer>
          <p className="data-source-label">Source: Google Ads API, Meta Marketing API</p>
        </div>

        {/* ROAS Comparison */}
        <div className="card slide-up">
          <h3 className="card-header !text-sm !text-slate-700 mb-3"><Tip label="ROAS" full="Return on Ad Spend" /> by Campaign</h3>
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={roasChartData} layout="vertical">
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis type="number" tick={{ fontSize: 9, fill: '#94a3b8' }} tickFormatter={(v: number) => `${v}x`} />
              <YAxis type="category" dataKey="name" width={130} tick={{ fontSize: 9, fill: '#64748b' }} />
              <RTooltip contentStyle={{ fontSize: '10px', borderRadius: '8px' }}
                content={({ active, payload }) => {
                  if (!active || !payload?.[0]) return null;
                  const d = payload[0].payload;
                  return (
                    <div className="bg-white border border-slate-200 rounded-lg p-2 shadow-sm text-[10px]">
                      <p className="font-bold text-slate-700">{d.name}</p>
                      <p>ROAS: <span className={d.roas >= 3 ? 'text-emerald-600' : d.roas >= 2 ? 'text-amber-600' : 'text-red-600'}>{d.roas.toFixed(2)}x</span></p>
                      <p>CPA: {fmt(d.cpa)}</p>
                      <p className="text-slate-400">{d.platform}</p>
                    </div>
                  );
                }}
              />
              <Bar dataKey="roas" name="ROAS" radius={[0, 4, 4, 0]} barSize={14}>
                {roasChartData.map((entry, i) => (
                  <Cell key={i} fill={entry.roas >= 3 ? '#10b981' : entry.roas >= 2 ? '#f59e0b' : '#ef4444'} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
          <p className="data-source-label">Green: ROAS 3x+ | Amber: 2-3x | Red: below 2x</p>
        </div>
      </div>

      {/* Filters + Compare toggle */}
      <div className="card !py-4">
        <div className="flex flex-wrap items-center gap-3">
          <input type="text" placeholder="Search campaigns..." value={search} onChange={e => setSearch(e.target.value)}
            className="flex-1 min-w-[180px] px-3 py-2 border border-slate-200 rounded-lg text-sm placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500" />
          <select value={filterPlatform} onChange={e => setFilterPlatform(e.target.value)}
            className="px-3 py-2 border border-slate-200 rounded-lg text-sm bg-white">
            <option value="all">All Platforms</option>
            {platforms.map(p => <option key={p} value={p}>{p}</option>)}
          </select>
          <select value={filterStatus} onChange={e => setFilterStatus(e.target.value)}
            className="px-3 py-2 border border-slate-200 rounded-lg text-sm bg-white">
            <option value="all">All Statuses</option>
            {statuses.map(s => <option key={s} value={s}>{s.charAt(0).toUpperCase() + s.slice(1)}</option>)}
          </select>

          <button onClick={() => { setCompareMode(!compareMode); if (compareMode) setCompareIds(new Set()); }}
            className={`flex items-center gap-1.5 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
              compareMode ? 'bg-indigo-600 text-white' : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
            }`}>
            <GitCompare size={14} />
            {compareMode ? `Comparing (${compareIds.size})` : 'Compare'}
          </button>

          {compareMode && compareIds.size >= 2 && (
            <button onClick={() => setSelectedId(null)}
              className="px-3 py-2 rounded-lg text-sm font-medium bg-indigo-100 text-indigo-700 hover:bg-indigo-200 transition-colors">
              View Comparison ↓
            </button>
          )}

          <span className="text-xs text-slate-400 ml-auto">{sorted.length} campaigns</span>
        </div>
      </div>

      {/* Table */}
      <div className="card !p-0 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 border-b border-slate-100">
              <tr>
                {compareMode && <th className="px-3 py-3 w-10"></th>}
                <SortHeader col="campaign_name">Campaign</SortHeader>
                <SortHeader col="platform">Platform</SortHeader>
                <SortHeader col="type">Type</SortHeader>
                <SortHeader col="status">Status</SortHeader>
                <SortHeader col="daily_budget">Budget</SortHeader>
                <SortHeader col="total_spend">Spend</SortHeader>
                <SortHeader col="total_revenue">Revenue</SortHeader>
                <SortHeader col="roas"><Tip label="ROAS" full="Return on Ad Spend — Revenue ÷ Spend" /></SortHeader>
                <SortHeader col="cpa"><Tip label="CPA" full="Cost Per Acquisition — Spend ÷ Conversions" /></SortHeader>
                <SortHeader col="conversions">Conv.</SortHeader>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-50">
              {paginatedCampaigns.map(c => {
                const isSelected = selectedId === c.id;
                const isComparing = compareIds.has(c.id);
                return (
                  <tr key={c.id}
                    onClick={() => { if (!compareMode) setSelectedId(isSelected ? null : c.id); }}
                    className={`cursor-pointer transition-colors ${
                      isSelected ? 'bg-blue-50' : isComparing ? 'bg-indigo-50/50' : 'hover:bg-slate-50'
                    }`}>
                    {compareMode && (
                      <td className="px-3 py-3">
                        <button onClick={e => { e.stopPropagation(); toggleCompare(c.id); }}
                          className={`w-5 h-5 rounded border-2 flex items-center justify-center transition-colors ${
                            isComparing ? 'bg-indigo-600 border-indigo-600 text-white' : 'border-slate-300 hover:border-indigo-400'
                          }`}>
                          {isComparing && <span className="text-[10px] font-bold">✓</span>}
                        </button>
                      </td>
                    )}
                    <td className="px-3 py-3 font-medium text-slate-800 max-w-[220px]">
                      <span className="truncate block">{c.campaign_name}</span>
                    </td>
                    <td className="px-3 py-3">{platformBadge(c.platform)}</td>
                    <td className="px-3 py-3 text-slate-500 capitalize text-xs">{c.type}</td>
                    <td className="px-3 py-3">{statusBadge(c.status)}</td>
                    <td className="px-3 py-3 text-slate-600 text-xs">{fmt(c.daily_budget)}/d</td>
                    <td className="px-3 py-3 text-slate-600">{fmt(c.total_spend)}</td>
                    <td className="px-3 py-3 font-medium text-slate-800">{fmt(c.total_revenue)}</td>
                    <td className={`px-3 py-3 font-bold ${roasColor(c.roas)}`}>{c.roas.toFixed(2)}x</td>
                    <td className="px-3 py-3 text-slate-600">{fmt(c.cpa)}</td>
                    <td className="px-3 py-3 text-slate-600">{c.conversions.toLocaleString()}</td>
                  </tr>
                );
              })}
              {sorted.length === 0 && (
                <tr><td colSpan={compareMode ? 12 : 11} className="px-4 py-12 text-center text-slate-400">No campaigns match your filters</td></tr>
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        {totalPages > 1 && (
          <div className="px-4 py-3 border-t border-slate-100 flex items-center justify-between">
            <p className="text-xs text-slate-400">
              Showing {page * PAGE_SIZE + 1}–{Math.min((page + 1) * PAGE_SIZE, sorted.length)} of {sorted.length}
            </p>
            <div className="flex items-center gap-1">
              <button onClick={() => setPage(0)} disabled={page === 0}
                className="px-2 py-1 text-xs rounded-md border border-slate-200 text-slate-500 hover:bg-slate-50 disabled:opacity-30 disabled:cursor-not-allowed">
                ««
              </button>
              <button onClick={() => setPage(p => Math.max(0, p - 1))} disabled={page === 0}
                className="px-2.5 py-1 text-xs rounded-md border border-slate-200 text-slate-500 hover:bg-slate-50 disabled:opacity-30 disabled:cursor-not-allowed">
                ‹ Prev
              </button>
              {Array.from({ length: totalPages }, (_, i) => (
                <button key={i} onClick={() => setPage(i)}
                  className={`w-7 h-7 text-xs rounded-md border transition-colors ${
                    i === page
                      ? 'bg-indigo-600 text-white border-indigo-600'
                      : 'border-slate-200 text-slate-500 hover:bg-slate-50'
                  }`}>
                  {i + 1}
                </button>
              ))}
              <button onClick={() => setPage(p => Math.min(totalPages - 1, p + 1))} disabled={page === totalPages - 1}
                className="px-2.5 py-1 text-xs rounded-md border border-slate-200 text-slate-500 hover:bg-slate-50 disabled:opacity-30 disabled:cursor-not-allowed">
                Next ›
              </button>
              <button onClick={() => setPage(totalPages - 1)} disabled={page === totalPages - 1}
                className="px-2 py-1 text-xs rounded-md border border-slate-200 text-slate-500 hover:bg-slate-50 disabled:opacity-30 disabled:cursor-not-allowed">
                »»
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Compare panel */}
      {compareMode && compareCampaigns.length >= 2 && (
        <ComparePanel campaigns={compareCampaigns} onClose={() => { setCompareMode(false); setCompareIds(new Set()); }} />
      )}

      {/* Detail panel */}
      {!compareMode && selectedCampaign && (
        <CampaignDetail campaign={selectedCampaign} onClose={() => setSelectedId(null)} />
      )}
    </div>
  );
}
