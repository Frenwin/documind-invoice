import { useEffect, useState } from "react";
import {
  BarChart, Bar, LineChart, Line, PieChart, Pie, Cell,
  AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer,
} from "recharts";
import {
  FileText, CheckCircle, AlertCircle, TrendingUp,
  Clock, Percent, Download, BarChart2,
} from "lucide-react";
import { analyticsService, exportService } from "../services/api";

const MONTH_NAMES = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
const COLORS = ["#3b82f6","#8b5cf6","#06b6d4","#10b981","#f59e0b","#ef4444","#ec4899","#a78bfa"];

function formatIDR(n) {
  if (n == null || n === "") return "—";
  if (n >= 1_000_000_000) return `Rp ${(n / 1_000_000_000).toFixed(1)}B`;
  if (n >= 1_000_000)     return `Rp ${(n / 1_000_000).toFixed(1)}M`;
  if (n >= 1_000)         return `Rp ${(n / 1_000).toFixed(0)}K`;
  return `Rp ${n.toLocaleString("id-ID")}`;
}

// ── Stat Card ─────────────────────────────────────────────────────────────────
function StatCard({ icon: Icon, label, value, sub, gradient }) {
  return (
    <div className="relative overflow-hidden bg-gray-800/50 border border-gray-700/60 rounded-2xl p-5 flex flex-col gap-3 hover:border-gray-600 transition-all duration-200">
      {/* Subtle gradient blob */}
      <div className={`absolute -top-4 -right-4 w-20 h-20 rounded-full opacity-15 blur-xl ${gradient}`} />

      <div className="flex items-center justify-between">
        <span className="text-xs font-medium text-gray-400 uppercase tracking-wider">{label}</span>
        <div className={`p-2 rounded-xl ${gradient} bg-opacity-20`}>
          <Icon size={16} className="text-white" />
        </div>
      </div>

      <div>
        <p className="text-3xl font-bold text-white leading-none">{value ?? "—"}</p>
        {sub && <p className="text-xs text-gray-500 mt-1.5">{sub}</p>}
      </div>
    </div>
  );
}

// ── Chart Card ────────────────────────────────────────────────────────────────
function ChartCard({ title, children, hasData }) {
  return (
    <div className="bg-gray-800/50 border border-gray-700/60 rounded-2xl p-5">
      <h2 className="text-sm font-semibold text-white mb-5">{title}</h2>
      {hasData ? children : (
        <div className="flex flex-col items-center justify-center h-[200px] text-gray-600 gap-2">
          <BarChart2 size={32} className="opacity-30" />
          <p className="text-sm">No data yet</p>
        </div>
      )}
    </div>
  );
}

// ── Tooltip ───────────────────────────────────────────────────────────────────
const ChartTooltip = ({ active, payload, label, formatter }) => {
  if (!active || !payload?.length) return null;
  return (
    <div className="bg-gray-900 border border-gray-700 rounded-xl px-3 py-2 text-xs shadow-xl">
      {label && <p className="text-gray-400 mb-1.5 font-medium">{label}</p>}
      {payload.map((p) => (
        <p key={p.name} style={{ color: p.color }} className="font-semibold">
          {p.name}: {formatter ? formatter(p.value) : p.value}
        </p>
      ))}
    </div>
  );
};

// ── Main Page ─────────────────────────────────────────────────────────────────
export default function DashboardPage() {
  const [summary,    setSummary]    = useState(null);
  const [trends,     setTrends]     = useState([]);
  const [vendors,    setVendors]    = useState([]);
  const [confidence, setConfidence] = useState([]);
  const [loading,    setLoading]    = useState(true);
  const [exporting,  setExporting]  = useState(false);

  useEffect(() => {
    Promise.all([
      analyticsService.summary(),
      analyticsService.trends(),
      analyticsService.vendors(),
      analyticsService.confidence(),
    ]).then(([s, t, v, c]) => {
      setSummary(s);
      setTrends(t.map((d) => ({ ...d, name: MONTH_NAMES[d.month - 1] })));
      setVendors(v);
      setConfidence(c);
    }).finally(() => setLoading(false));
  }, []);

  const handleExport = async () => {
    setExporting(true);
    try { await exportService.csv(); } finally { setExporting(false); }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-blue-500" />
      </div>
    );
  }

  const successRate = summary?.total_invoices
    ? Math.round((summary.completed / summary.total_invoices) * 100) : 0;
  const pendingCount = (summary?.pending || 0) + (summary?.processing || 0);

  const confLabels = { 0:"0–20%", 0.2:"20–40%", 0.4:"40–60%", 0.6:"60–80%", 0.8:"80–100%" };
  const confData   = confidence.map((c) => ({ label: confLabels[c._id] || String(c._id), count: c.count }));

  const STAT_CARDS = [
    { icon: FileText,    label: "Total Invoices",       value: summary?.total_invoices ?? 0,              sub: "All time",                             gradient: "bg-blue-500" },
    { icon: TrendingUp,  label: "Total Spending",       value: formatIDR(summary?.total_amount),          sub: "Completed invoices",                   gradient: "bg-violet-500" },
    { icon: CheckCircle, label: "Completed",            value: summary?.completed ?? 0,                   sub: `${successRate}% success rate`,          gradient: "bg-emerald-500" },
    { icon: AlertCircle, label: "Failed",               value: summary?.failed ?? 0,                      sub: "Processing errors",                    gradient: "bg-red-500" },
    { icon: Clock,       label: "Pending / Processing", value: pendingCount,                              sub: "In queue",                             gradient: "bg-amber-500" },
    { icon: Percent,     label: "Avg Confidence",       value: summary?.avg_confidence != null ? `${(summary.avg_confidence * 100).toFixed(0)}%` : "—", sub: "NLP extraction score", gradient: "bg-cyan-500" },
  ];

  return (
    <div className="space-y-6 max-w-7xl">

      {/* Header */}
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Dashboard</h1>
          <p className="text-gray-400 text-sm mt-1">Invoice processing analytics overview</p>
        </div>
        <button
          onClick={handleExport}
          disabled={exporting}
          className="flex items-center gap-2 px-4 py-2.5 bg-blue-600 hover:bg-blue-500
            disabled:opacity-50 text-white text-sm font-semibold rounded-xl transition-colors"
        >
          <Download size={15} />
          {exporting ? "Exporting..." : "Export CSV"}
        </button>
      </div>

      {/* Stat Cards — 3 columns on md, 6 on xl */}
      <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-4">
        {STAT_CARDS.map((card) => <StatCard key={card.label} {...card} />)}
      </div>

      {/* Charts Row 1 */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <ChartCard title="Monthly Invoice Volume" hasData={trends.length > 0}>
          <ResponsiveContainer width="100%" height={210}>
            <BarChart data={trends} barSize={20} margin={{ top: 0, right: 0, left: -20, bottom: 0 }}>
              <XAxis dataKey="name" tick={{ fill: "#6b7280", fontSize: 11 }} axisLine={false} tickLine={false} />
              <YAxis tick={{ fill: "#6b7280", fontSize: 11 }} axisLine={false} tickLine={false} />
              <Tooltip content={<ChartTooltip />} cursor={{ fill: "rgba(255,255,255,0.04)" }} />
              <Bar dataKey="count" name="Invoices" radius={[6,6,0,0]}>
                {trends.map((_, i) => <Cell key={i} fill={i % 2 === 0 ? "#3b82f6" : "#60a5fa"} />)}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard title="Monthly Spending (IDR)" hasData={trends.length > 0}>
          <ResponsiveContainer width="100%" height={210}>
            <AreaChart data={trends} margin={{ top: 5, right: 0, left: -10, bottom: 0 }}>
              <defs>
                <linearGradient id="spendGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%"  stopColor="#8b5cf6" stopOpacity={0.35} />
                  <stop offset="95%" stopColor="#8b5cf6" stopOpacity={0} />
                </linearGradient>
              </defs>
              <XAxis dataKey="name" tick={{ fill: "#6b7280", fontSize: 11 }} axisLine={false} tickLine={false} />
              <YAxis tick={{ fill: "#6b7280", fontSize: 11 }} axisLine={false} tickLine={false}
                tickFormatter={(v) => `${(v / 1e6).toFixed(0)}M`} />
              <Tooltip content={<ChartTooltip formatter={formatIDR} />} cursor={{ stroke: "#8b5cf6", strokeWidth: 1, strokeDasharray: "4 4" }} />
              <Area type="monotone" dataKey="total_amount" name="Amount"
                stroke="#8b5cf6" strokeWidth={2.5} fill="url(#spendGrad)" dot={{ fill: "#8b5cf6", r: 3 }} />
            </AreaChart>
          </ResponsiveContainer>
        </ChartCard>
      </div>

      {/* Charts Row 2 */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {/* Vendor Pie */}
        <ChartCard title="Top Vendors by Amount" hasData={vendors.length > 0}>
          <div className="flex items-center gap-6">
            <div className="flex-shrink-0">
              <ResponsiveContainer width={180} height={180}>
                <PieChart>
                  <Pie data={vendors} dataKey="total_amount" nameKey="vendor"
                    cx="50%" cy="50%" innerRadius={52} outerRadius={80} paddingAngle={3}>
                    {vendors.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
                  </Pie>
                  <Tooltip formatter={(v) => formatIDR(v)}
                    contentStyle={{ background:"#111827", border:"1px solid #374151", borderRadius:12, fontSize:12 }} />
                </PieChart>
              </ResponsiveContainer>
            </div>
            <div className="flex-1 space-y-2.5 min-w-0">
              {vendors.slice(0, 6).map((v, i) => (
                <div key={i} className="flex items-center justify-between gap-3 min-w-0">
                  <div className="flex items-center gap-2 min-w-0">
                    <div className="w-2 h-2 rounded-full flex-shrink-0" style={{ background: COLORS[i % COLORS.length] }} />
                    <span className="text-xs text-gray-300 truncate">{v.vendor}</span>
                  </div>
                  <span className="text-xs font-semibold text-white flex-shrink-0">{formatIDR(v.total_amount)}</span>
                </div>
              ))}
            </div>
          </div>
        </ChartCard>

        {/* Confidence Distribution */}
        <ChartCard title="Extraction Confidence Distribution" hasData={confData.length > 0}>
          <ResponsiveContainer width="100%" height={180}>
            <BarChart data={confData} barSize={28} margin={{ top: 0, right: 0, left: -20, bottom: 0 }}>
              <XAxis dataKey="label" tick={{ fill: "#6b7280", fontSize: 10 }} axisLine={false} tickLine={false} />
              <YAxis tick={{ fill: "#6b7280", fontSize: 11 }} axisLine={false} tickLine={false} />
              <Tooltip contentStyle={{ background:"#111827", border:"1px solid #374151", borderRadius:12, fontSize:12 }}
                cursor={{ fill: "rgba(255,255,255,0.04)" }} />
              <Bar dataKey="count" name="Invoices" radius={[6,6,0,0]}>
                {confData.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>
      </div>

      {/* Status Breakdown */}
      {summary && (
        <div className="bg-gray-800/50 border border-gray-700/60 rounded-2xl p-5">
          <h2 className="text-sm font-semibold text-white mb-4">Processing Status Breakdown</h2>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            {[
              { label:"Completed",  value: summary.completed,          color:"bg-emerald-500", bar:"bg-emerald-500" },
              { label:"Pending",    value: summary.pending,            color:"bg-amber-500",   bar:"bg-amber-500" },
              { label:"Processing", value: summary.processing || 0,   color:"bg-blue-500",    bar:"bg-blue-500" },
              { label:"Failed",     value: summary.failed,             color:"bg-red-500",     bar:"bg-red-500" },
            ].map(({ label, value, color, bar }) => {
              const pct = summary.total_invoices ? Math.round((value / summary.total_invoices) * 100) : 0;
              return (
                <div key={label} className="bg-gray-700/30 rounded-xl p-4 space-y-2">
                  <div className="flex items-center gap-2">
                    <div className={`w-2 h-2 rounded-full ${color}`} />
                    <span className="text-xs text-gray-400 font-medium">{label}</span>
                  </div>
                  <p className="text-2xl font-bold text-white">{value ?? 0}</p>
                  <div>
                    <div className="bg-gray-600/50 rounded-full h-1.5">
                      <div className={`h-1.5 rounded-full ${bar} transition-all duration-500`} style={{ width: `${pct}%` }} />
                    </div>
                    <p className="text-xs text-gray-500 mt-1">{pct}% of total</p>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

    </div>
  );
}
