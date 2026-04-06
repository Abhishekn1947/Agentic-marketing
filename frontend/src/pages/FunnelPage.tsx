import { useEffect, useState } from 'react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from 'recharts';
import { ArrowDown, Monitor, Smartphone, Tablet } from 'lucide-react';
import api from '../api/client';
import type { FunnelStep } from '../types';

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

interface DeviceBreakdown {
  step: string;
  desktop: number;
  mobile: number;
  tablet: number;
}

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

const STEP_LABELS: Record<string, string> = {
  page_view: 'Page View',
  product_view: 'Product View',
  add_to_cart: 'Add to Cart',
  begin_checkout: 'Begin Checkout',
  purchase: 'Purchase',
};

const STEP_GRADIENTS = [
  ['#3b82f6', '#2563eb'],
  ['#6366f1', '#4f46e5'],
  ['#8b5cf6', '#7c3aed'],
  ['#a855f7', '#9333ea'],
  ['#22c55e', '#16a34a'],
];

function formatNumber(n: number): string {
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(1)}M`;
  if (n >= 1_000) return `${(n / 1_000).toFixed(1)}K`;
  return n.toLocaleString();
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
// Funnel Bar Component
// ---------------------------------------------------------------------------

function FunnelBar({
  step,
  index,
  maxCount,
  dropoff,
  isLast,
}: {
  step: FunnelStep;
  index: number;
  maxCount: number;
  dropoff: number;
  isLast: boolean;
}) {
  const widthPct = Math.max((step.count / maxCount) * 100, 12);
  const [colorStart, colorEnd] = STEP_GRADIENTS[index] || ['#3b82f6', '#2563eb'];
  const label = STEP_LABELS[step.step] || step.step;

  return (
    <div className="flex flex-col items-center w-full">
      <div className="w-full flex items-center gap-4">
        <div className="w-32 text-right">
          <p className="text-sm font-medium text-slate-700">{label}</p>
        </div>
        <div className="flex-1 relative">
          <div
            className="funnel-bar h-12 flex items-center justify-between px-4 transition-all duration-500 mx-auto"
            style={{
              width: `${widthPct}%`,
              background: `linear-gradient(135deg, ${colorStart} 0%, ${colorEnd} 100%)`,
              boxShadow: `0 2px 8px ${colorStart}33`,
            }}
          >
            <span className="text-white font-bold text-sm relative z-10">{formatNumber(step.count)}</span>
            <span className="text-white/80 text-xs font-medium relative z-10">
              {index === 0 ? '100%' : `${(100 - step.dropoff_pct).toFixed(1)}%`}
            </span>
          </div>
        </div>
      </div>
      {!isLast && (
        <div className="flex items-center gap-2 py-1.5 text-slate-400">
          <ArrowDown size={16} />
          <span className="text-xs font-medium text-red-500">
            -{dropoff.toFixed(1)}% drop-off
          </span>
        </div>
      )}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Custom Tooltip
// ---------------------------------------------------------------------------

function ChartTooltip({ active, payload, label }: any) {
  if (!active || !payload?.length) return null;
  return (
    <div className="bg-white border border-slate-200 rounded-lg shadow-lg p-3 text-sm">
      <p className="font-medium text-slate-700 mb-1">{STEP_LABELS[label] || label}</p>
      {payload.map((entry: any) => (
        <p key={entry.name} style={{ color: entry.color }} className="flex items-center gap-1">
          <span className="capitalize">{entry.name}:</span> {formatNumber(entry.value)}
        </p>
      ))}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Funnel Page
// ---------------------------------------------------------------------------

export default function FunnelPage() {
  const [steps, setSteps] = useState<FunnelStep[]>([]);
  const [deviceData, setDeviceData] = useState<DeviceBreakdown[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function fetchData() {
      try {
        const [funnelRes, deviceRes] = await Promise.all([
          api.get<FunnelStep[]>('/funnel/overview'),
          api.get('/funnel/breakdown', { params: { by: 'device' } }),
        ]);
        setSteps(funnelRes.data);

        // Transform device breakdown: API may return different shapes
        const raw = deviceRes.data;
        if (Array.isArray(raw) && raw.length > 0) {
          // If it's already in the grouped format
          if (raw[0].desktop !== undefined) {
            setDeviceData(raw);
          } else {
            // Pivot from flat rows: [{step, device, count}, ...]
            const grouped: Record<string, DeviceBreakdown> = {};
            for (const row of raw) {
              if (!grouped[row.step]) {
                grouped[row.step] = { step: row.step, desktop: 0, mobile: 0, tablet: 0 };
              }
              grouped[row.step][row.device as keyof Omit<DeviceBreakdown, 'step'>] = row.count;
            }
            const order = ['page_view', 'product_view', 'add_to_cart', 'begin_checkout', 'purchase'];
            setDeviceData(order.map((s) => grouped[s] || { step: s, desktop: 0, mobile: 0, tablet: 0 }));
          }
        }
      } catch (err) {
        console.error('Failed to load funnel data', err);
      } finally {
        setLoading(false);
      }
    }
    fetchData();
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="loading-spinner" />
      </div>
    );
  }

  const maxCount = steps.length > 0 ? steps[0].count : 1;
  const overallConversion = steps.length >= 2
    ? ((steps[steps.length - 1].count / steps[0].count) * 100).toFixed(2)
    : '0';

  return (
    <div className="space-y-8">
      {/* Header Stats */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="kpi-card kpi-card--blue fade-in">
          <p className="metric-label">Total Visitors</p>
          <p className="metric-value mt-1">{formatNumber(maxCount)}</p>
        </div>
        <div className="kpi-card kpi-card--emerald fade-in">
          <p className="metric-label">Total Purchases</p>
          <p className="metric-value mt-1 !text-emerald-600">
            {steps.length > 0 ? formatNumber(steps[steps.length - 1].count) : '0'}
          </p>
        </div>
        <div className="kpi-card kpi-card--violet fade-in">
          <p className="metric-label">
            Overall <Acronym short="CVR" full="Conversion Rate" />
          </p>
          <p className="metric-value mt-1 !text-violet-600">{overallConversion}%</p>
        </div>
      </div>

      {/* Funnel Visualization */}
      <div className="card slide-up">
        <h3 className="card-header text-sm !text-slate-700 mb-6">Conversion Funnel</h3>
        <div className="flex flex-col gap-0 items-center">
          {steps.map((step, i) => {
            const dropoff = i < steps.length - 1
              ? ((step.count - steps[i + 1].count) / step.count) * 100
              : 0;
            return (
              <FunnelBar
                key={step.step}
                step={step}
                index={i}
                maxCount={maxCount}
                dropoff={dropoff}
                isLast={i === steps.length - 1}
              />
            );
          })}
        </div>
        <p className="data-source-label mt-4">
          Source: Customer Events (GA4 equivalent)
        </p>
      </div>

      {/* Device Breakdown */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        {/* Chart */}
        <div className="card slide-up">
          <h3 className="card-header text-sm !text-slate-700 mb-4">Funnel by Device</h3>
          <div className="chart-container">
            <ResponsiveContainer width="100%" height={320}>
              <BarChart data={deviceData}>
                <XAxis
                  dataKey="step"
                  tick={{ fontSize: 11, fill: '#94a3b8' }}
                  tickFormatter={(v: string) => STEP_LABELS[v] || v}
                />
                <YAxis
                  tick={{ fontSize: 11, fill: '#94a3b8' }}
                  tickFormatter={(v: number) => formatNumber(v)}
                />
                <Tooltip content={<ChartTooltip />} />
                <Legend wrapperStyle={{ fontSize: 12, paddingTop: 8 }} />
                <Bar dataKey="desktop" fill="#3b82f6" name="Desktop" radius={[4, 4, 0, 0]} />
                <Bar dataKey="mobile" fill="#8b5cf6" name="Mobile" radius={[4, 4, 0, 0]} />
                <Bar dataKey="tablet" fill="#f59e0b" name="Tablet" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <p className="data-source-label">
            Source: Customer Events (GA4 equivalent)
          </p>
        </div>

        {/* Table */}
        <div className="card !p-0 overflow-hidden slide-up">
          <div className="px-6 py-4 border-b border-slate-100">
            <h3 className="card-header text-sm !text-slate-700">Device Comparison</h3>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 border-b border-slate-100">
                <tr>
                  <th className="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider">Step</th>
                  <th className="px-4 py-3 text-right text-xs font-semibold text-slate-500 uppercase tracking-wider">
                    <span className="inline-flex items-center gap-1"><Monitor size={12} /> Desktop</span>
                  </th>
                  <th className="px-4 py-3 text-right text-xs font-semibold text-slate-500 uppercase tracking-wider">
                    <span className="inline-flex items-center gap-1"><Smartphone size={12} /> Mobile</span>
                  </th>
                  <th className="px-4 py-3 text-right text-xs font-semibold text-slate-500 uppercase tracking-wider">
                    <span className="inline-flex items-center gap-1"><Tablet size={12} /> Tablet</span>
                  </th>
                  <th className="px-4 py-3 text-right text-xs font-semibold text-slate-500 uppercase tracking-wider">Total</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-50">
                {deviceData.map((row) => {
                  const total = row.desktop + row.mobile + row.tablet;
                  return (
                    <tr key={row.step} className="table-row hover:bg-slate-50 transition-colors">
                      <td className="px-4 py-3 font-medium text-slate-800">{STEP_LABELS[row.step] || row.step}</td>
                      <td className="px-4 py-3 text-right text-slate-600">{formatNumber(row.desktop)}</td>
                      <td className="px-4 py-3 text-right text-slate-600">{formatNumber(row.mobile)}</td>
                      <td className="px-4 py-3 text-right text-slate-600">{formatNumber(row.tablet)}</td>
                      <td className="px-4 py-3 text-right font-semibold text-slate-800">{formatNumber(total)}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
