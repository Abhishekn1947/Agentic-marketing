import { useEffect, useState } from 'react';
import {
  PieChart,
  Pie,
  Cell,
  Tooltip,
  ResponsiveContainer,
  Legend,
  BarChart,
  Bar,
  XAxis,
  YAxis,
} from 'recharts';
import { Users } from 'lucide-react';
import api from '../api/client';
import type { CustomerSegment } from '../types';

// ---------------------------------------------------------------------------
// Constants
// ---------------------------------------------------------------------------

const SEGMENT_COLORS: Record<string, string> = {
  gift_buyer: '#a855f7',
  loyal_repeater: '#10b981',
  new_single: '#3b82f6',
  holiday_one_time: '#f97316',
  lapsed: '#ef4444',
};

const SEGMENT_LABELS: Record<string, string> = {
  gift_buyer: 'Gift Buyer',
  loyal_repeater: 'Loyal Repeater',
  new_single: 'New Single',
  holiday_one_time: 'Holiday One-Time',
  lapsed: 'Lapsed',
};

const SEGMENT_BG: Record<string, string> = {
  gift_buyer: 'bg-purple-100 text-purple-800 border border-purple-200',
  loyal_repeater: 'bg-emerald-100 text-emerald-800 border border-emerald-200',
  new_single: 'bg-blue-100 text-blue-800 border border-blue-200',
  holiday_one_time: 'bg-orange-100 text-orange-800 border border-orange-200',
  lapsed: 'bg-red-100 text-red-800 border border-red-200',
};

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function formatCurrency(v: number): string {
  return `$${v.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

function formatNumber(n: number): string {
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(1)}M`;
  if (n >= 1_000) return `${(n / 1_000).toFixed(1)}K`;
  return n.toLocaleString();
}

function segmentLabel(s: string): string {
  return SEGMENT_LABELS[s] || s.replace(/_/g, ' ');
}

function segmentBadge(segment: string) {
  const cls = SEGMENT_BG[segment] || 'bg-slate-100 text-slate-700 border border-slate-200';
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold ${cls}`}>
      {segmentLabel(segment)}
    </span>
  );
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
// Custom Pie Label
// ---------------------------------------------------------------------------

function renderCustomLabel({
  cx,
  cy,
  midAngle,
  innerRadius,
  outerRadius,
  percent,
}: any) {
  const RADIAN = Math.PI / 180;
  const radius = innerRadius + (outerRadius - innerRadius) * 0.5;
  const x = cx + radius * Math.cos(-midAngle * RADIAN);
  const y = cy + radius * Math.sin(-midAngle * RADIAN);

  if (percent < 0.05) return null;

  return (
    <text x={x} y={y} fill="white" textAnchor="middle" dominantBaseline="central" fontSize={12} fontWeight={600}>
      {`${(percent * 100).toFixed(0)}%`}
    </text>
  );
}

// ---------------------------------------------------------------------------
// Custom Tooltip
// ---------------------------------------------------------------------------

function PieTooltipContent({ active, payload }: any) {
  if (!active || !payload?.length) return null;
  const d = payload[0];
  return (
    <div className="bg-white border border-slate-200 rounded-lg shadow-lg p-3 text-sm">
      <p className="font-medium text-slate-700">{d.name}</p>
      <p className="text-slate-500 mt-1">Count: <span className="font-semibold text-slate-700">{formatNumber(d.value)}</span></p>
    </div>
  );
}

function BarTooltipContent({ active, payload, label }: any) {
  if (!active || !payload?.length) return null;
  return (
    <div className="bg-white border border-slate-200 rounded-lg shadow-lg p-3 text-sm">
      <p className="font-medium text-slate-700 mb-1">{segmentLabel(label)}</p>
      {payload.map((entry: any) => (
        <p key={entry.name} style={{ color: entry.color }}>
          {entry.name}: {entry.name.includes('LTV') || entry.name.includes('AOV') ? formatCurrency(entry.value) : entry.value.toFixed(1)}
        </p>
      ))}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Customers Page
// ---------------------------------------------------------------------------

export default function CustomersPage() {
  const [segments, setSegments] = useState<CustomerSegment[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get<CustomerSegment[]>('/customers/segments')
      .then((res) => setSegments(res.data))
      .catch((err) => console.error('Failed to load segments', err))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="loading-spinner" />
      </div>
    );
  }

  const totalCustomers = segments.reduce((s, seg) => s + seg.count, 0);

  const pieData = segments.map((seg) => ({
    name: segmentLabel(seg.segment),
    value: seg.count,
    segment: seg.segment,
  }));

  const ltvData = segments.map((seg) => ({
    segment: seg.segment,
    avg_ltv: seg.avg_ltv,
    avg_aov: seg.avg_aov,
  }));

  return (
    <div className="space-y-8">
      {/* Summary cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="kpi-card kpi-card--blue fade-in">
          <div className="flex items-center gap-3">
            <div className="p-3 rounded-lg bg-blue-50 text-blue-600">
              <Users size={20} />
            </div>
            <div>
              <p className="metric-label">Total Customers</p>
              <p className="metric-value mt-1">{formatNumber(totalCustomers)}</p>
            </div>
          </div>
        </div>
        <div className="kpi-card kpi-card--violet fade-in">
          <p className="metric-label">Segments</p>
          <p className="metric-value mt-1">{segments.length}</p>
        </div>
        <div className="kpi-card kpi-card--emerald fade-in">
          <p className="metric-label">
            Highest Avg <Acronym short="LTV" full="Lifetime Value" />
          </p>
          {segments.length > 0 && (() => {
            const best = [...segments].sort((a, b) => b.avg_ltv - a.avg_ltv)[0];
            return (
              <>
                <p className="metric-value mt-1 !text-emerald-600">{formatCurrency(best.avg_ltv)}</p>
                <div className="mt-1">{segmentBadge(best.segment)}</div>
              </>
            );
          })()}
        </div>
        <div className="kpi-card kpi-card--amber fade-in">
          <p className="metric-label">Highest Avg Orders</p>
          {segments.length > 0 && (() => {
            const best = [...segments].sort((a, b) => b.avg_orders - a.avg_orders)[0];
            return (
              <>
                <p className="metric-value mt-1 !text-amber-600">{best.avg_orders.toFixed(1)}</p>
                <div className="mt-1">{segmentBadge(best.segment)}</div>
              </>
            );
          })()}
        </div>
      </div>

      {/* Charts row */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        {/* Pie Chart */}
        <div className="card slide-up">
          <h3 className="card-header text-sm !text-slate-700 mb-4">Segment Distribution</h3>
          <div className="chart-container">
            <ResponsiveContainer width="100%" height={350}>
              <PieChart>
                <Pie
                  data={pieData}
                  cx="50%"
                  cy="50%"
                  outerRadius={130}
                  innerRadius={60}
                  dataKey="value"
                  nameKey="name"
                  labelLine={false}
                  label={renderCustomLabel}
                  strokeWidth={2}
                  stroke="#fff"
                >
                  {pieData.map((entry) => (
                    <Cell
                      key={entry.segment}
                      fill={SEGMENT_COLORS[entry.segment] || '#94a3b8'}
                    />
                  ))}
                </Pie>
                <Tooltip content={<PieTooltipContent />} />
                <Legend
                  wrapperStyle={{ fontSize: 12, paddingTop: 16 }}
                  formatter={(value: string) => <span className="text-slate-600">{value}</span>}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <p className="data-source-label">
            Source: Customer Profiles, Order History
          </p>
        </div>

        {/* LTV / AOV bar chart */}
        <div className="card slide-up">
          <h3 className="card-header text-sm !text-slate-700 mb-4">
            Avg <Acronym short="LTV" full="Lifetime Value" /> & <Acronym short="AOV" full="Average Order Value" /> by Segment
          </h3>
          <div className="chart-container">
            <ResponsiveContainer width="100%" height={350}>
              <BarChart data={ltvData}>
                <XAxis
                  dataKey="segment"
                  tick={{ fontSize: 11, fill: '#94a3b8' }}
                  tickFormatter={(v: string) => segmentLabel(v)}
                />
                <YAxis
                  tick={{ fontSize: 11, fill: '#94a3b8' }}
                  tickFormatter={(v: number) => `$${v}`}
                />
                <Tooltip content={<BarTooltipContent />} />
                <Legend wrapperStyle={{ fontSize: 12, paddingTop: 8 }} />
                <Bar dataKey="avg_ltv" fill="#3b82f6" name="Avg LTV" radius={[4, 4, 0, 0]} />
                <Bar dataKey="avg_aov" fill="#8b5cf6" name="Avg AOV" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <p className="data-source-label">
            Source: Customer Profiles, Order History
          </p>
        </div>
      </div>

      {/* Segments Table */}
      <div className="card !p-0 overflow-hidden slide-up">
        <div className="px-6 py-4 border-b border-slate-100">
          <h3 className="card-header text-sm !text-slate-700">Segment Details</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 border-b border-slate-100">
              <tr>
                <th className="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider">Segment</th>
                <th className="px-4 py-3 text-right text-xs font-semibold text-slate-500 uppercase tracking-wider">Count</th>
                <th className="px-4 py-3 text-right text-xs font-semibold text-slate-500 uppercase tracking-wider">% of Total</th>
                <th className="px-4 py-3 text-right text-xs font-semibold text-slate-500 uppercase tracking-wider">
                  Avg <Acronym short="LTV" full="Lifetime Value" />
                </th>
                <th className="px-4 py-3 text-right text-xs font-semibold text-slate-500 uppercase tracking-wider">Avg Orders</th>
                <th className="px-4 py-3 text-right text-xs font-semibold text-slate-500 uppercase tracking-wider">
                  Avg <Acronym short="AOV" full="Average Order Value" />
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-50">
              {segments.map((seg) => {
                const pct = totalCustomers > 0 ? ((seg.count / totalCustomers) * 100).toFixed(1) : '0';
                const color = SEGMENT_COLORS[seg.segment] || '#94a3b8';
                return (
                  <tr key={seg.segment} className="table-row hover:bg-slate-50 transition-colors">
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        <span className="w-3 h-3 rounded-full shrink-0" style={{ backgroundColor: color }} />
                        {segmentBadge(seg.segment)}
                      </div>
                    </td>
                    <td className="px-4 py-3 text-right font-medium text-slate-800">{formatNumber(seg.count)}</td>
                    <td className="px-4 py-3 text-right text-slate-600">{pct}%</td>
                    <td className="px-4 py-3 text-right font-medium text-slate-800">{formatCurrency(seg.avg_ltv)}</td>
                    <td className="px-4 py-3 text-right text-slate-600">{seg.avg_orders.toFixed(1)}</td>
                    <td className="px-4 py-3 text-right text-slate-600">{formatCurrency(seg.avg_aov)}</td>
                  </tr>
                );
              })}
              {segments.length === 0 && (
                <tr>
                  <td colSpan={6} className="px-4 py-8 text-center text-slate-400">
                    No segment data available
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
