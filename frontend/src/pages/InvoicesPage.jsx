import { useEffect, useState, useCallback, useRef } from "react";
import { Search, Trash2, ChevronDown, ChevronUp, FileText, Download, RefreshCw } from "lucide-react";
import { invoiceService, exportService } from "../services/api";
import { useToast } from "../components/ui/Toast";

const STATUS_TABS = [
  { key: null,          label: "All" },
  { key: "completed",   label: "Completed" },
  { key: "processing",  label: "Processing" },
  { key: "pending",     label: "Pending" },
  { key: "failed",      label: "Failed" },
];

const STATUS_STYLES = {
  completed:  "bg-green-500/20  text-green-400",
  processing: "bg-blue-500/20   text-blue-400",
  pending:    "bg-yellow-500/20 text-yellow-400",
  failed:     "bg-red-500/20    text-red-400",
};

function StatusBadge({ status }) {
  return (
    <span className={`text-xs px-2.5 py-0.5 rounded-full font-medium ${STATUS_STYLES[status] || "bg-gray-700 text-gray-400"}`}>
      {status}
    </span>
  );
}

function formatIDR(n) {
  if (n == null) return "—";
  return `Rp ${Number(n).toLocaleString("id-ID")}`;
}

function ConfidenceBar({ value }) {
  const pct = ((value || 0) * 100).toFixed(0);
  const color = value >= 0.8 ? "bg-green-500" : value >= 0.5 ? "bg-yellow-500" : "bg-red-500";
  return (
    <div className="flex items-center gap-2">
      <div className="flex-1 bg-gray-700 rounded-full h-1.5">
        <div className={`h-1.5 rounded-full transition-all ${color}`} style={{ width: `${pct}%` }} />
      </div>
      <span className="text-white text-xs w-8 text-right">{pct}%</span>
    </div>
  );
}

function InvoiceDetail({ d }) {
  if (!d) return <p className="text-gray-500 text-sm">No extracted data available.</p>;
  return (
    <div className="space-y-4">
      {/* Key fields grid */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
        <div>
          <p className="text-gray-500 text-xs mb-1 uppercase tracking-wide">Vendor</p>
          <p className="text-white font-medium">{d.vendor?.name ?? "—"}</p>
          {d.vendor?.tax_id && <p className="text-gray-400 text-xs mt-0.5">NPWP: {d.vendor.tax_id}</p>}
          {d.vendor?.email  && <p className="text-gray-400 text-xs">{d.vendor.email}</p>}
        </div>
        <div>
          <p className="text-gray-500 text-xs mb-1 uppercase tracking-wide">Buyer</p>
          <p className="text-white font-medium">{d.buyer?.name ?? "—"}</p>
          {d.buyer?.address && <p className="text-gray-400 text-xs mt-0.5">{d.buyer.address}</p>}
        </div>
        <div>
          <p className="text-gray-500 text-xs mb-1 uppercase tracking-wide">Dates</p>
          <p className="text-white">Issued: <span className="text-gray-300">{d.dates?.issued ?? "—"}</span></p>
          <p className="text-white mt-0.5">Due: <span className="text-gray-300">{d.dates?.due ?? "—"}</span></p>
        </div>
        <div>
          <p className="text-gray-500 text-xs mb-1 uppercase tracking-wide">Amounts</p>
          <p className="text-white font-semibold">{formatIDR(d.amounts?.total)}</p>
          {d.amounts?.subtotal && <p className="text-gray-400 text-xs mt-0.5">Sub: {formatIDR(d.amounts.subtotal)}</p>}
          {d.amounts?.tax      && <p className="text-gray-400 text-xs">Tax: {formatIDR(d.amounts.tax)}</p>}
          {d.amounts?.discount && <p className="text-gray-400 text-xs">Disc: {formatIDR(d.amounts.discount)}</p>}
        </div>
      </div>

      {/* Confidence */}
      <div>
        <p className="text-gray-500 text-xs mb-1.5 uppercase tracking-wide">Extraction Confidence</p>
        <ConfidenceBar value={d.extraction_confidence} />
      </div>

      {/* Line Items */}
      {d.line_items?.length > 0 && (
        <div>
          <p className="text-gray-500 text-xs mb-2 uppercase tracking-wide">Line Items ({d.line_items.length})</p>
          <div className="rounded-xl overflow-hidden border border-gray-700/50">
            <table className="w-full text-xs">
              <thead className="bg-gray-700/40">
                <tr className="text-gray-400">
                  <th className="text-left px-3 py-2">Description</th>
                  <th className="text-right px-3 py-2">Qty</th>
                  <th className="text-right px-3 py-2">Unit Price</th>
                  <th className="text-right px-3 py-2">Total</th>
                </tr>
              </thead>
              <tbody>
                {d.line_items.map((item, i) => (
                  <tr key={i} className="border-t border-gray-700/30 text-gray-300 hover:bg-gray-700/20">
                    <td className="px-3 py-2">{item.description}</td>
                    <td className="text-right px-3 py-2">{item.quantity}</td>
                    <td className="text-right px-3 py-2">{formatIDR(item.unit_price)}</td>
                    <td className="text-right px-3 py-2 font-medium text-white">{formatIDR(item.total)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}

function InvoiceRow({ invoice, onDelete }) {
  const [expanded, setExpanded] = useState(false);
  const d = invoice.extracted_data;

  return (
    <>
      <tr className="border-b border-gray-700/40 hover:bg-gray-800/40 transition-colors">
        <td className="py-3 px-4">
          <div className="flex items-center gap-2">
            <FileText size={14} className="text-gray-400 flex-shrink-0" />
            <span className="text-sm text-white truncate max-w-[180px]" title={invoice.original_filename}>
              {invoice.original_filename}
            </span>
          </div>
        </td>
        <td className="py-3 px-4 text-sm text-gray-300 font-mono">{d?.invoice_number ?? "—"}</td>
        <td className="py-3 px-4 text-sm text-gray-300 max-w-[140px] truncate">{d?.vendor?.name ?? "—"}</td>
        <td className="py-3 px-4 text-sm text-gray-200 font-medium">{formatIDR(d?.amounts?.total)}</td>
        <td className="py-3 px-4 text-sm text-gray-400">
          {new Date(invoice.uploaded_at).toLocaleDateString("id-ID")}
        </td>
        <td className="py-3 px-4">
          <StatusBadge status={invoice.status} />
        </td>
        <td className="py-3 px-4">
          <div className="flex items-center gap-2">
            <button
              onClick={() => setExpanded(!expanded)}
              title="Expand detail"
              className="p-1 rounded text-gray-400 hover:text-white hover:bg-gray-700 transition-colors"
            >
              {expanded ? <ChevronUp size={15} /> : <ChevronDown size={15} />}
            </button>
            <button
              onClick={() => onDelete(invoice.id)}
              title="Delete invoice"
              className="p-1 rounded text-gray-400 hover:text-red-400 hover:bg-red-900/20 transition-colors"
            >
              <Trash2 size={14} />
            </button>
          </div>
        </td>
      </tr>

      {expanded && (
        <tr className="bg-gray-800/20 border-b border-gray-700/40">
          <td colSpan={7} className="px-6 py-5">
            <InvoiceDetail d={d} />
          </td>
        </tr>
      )}
    </>
  );
}

// ── Main Page ─────────────────────────────────────────────────────────────────

export default function InvoicesPage() {
  const toast = useToast();
  const [data,      setData]      = useState({ invoices: [], total: 0 });
  const [search,    setSearch]    = useState("");
  const [statusTab, setStatusTab] = useState(null);
  const [loading,   setLoading]   = useState(true);
  const [page,      setPage]      = useState(1);
  const [exporting, setExporting] = useState(false);
  const PAGE_SIZE = 30;

  // Auto-refresh when there are pending/processing invoices
  const autoRefreshRef = useRef(null);

  const load = useCallback(async (silent = false) => {
    if (!silent) setLoading(true);
    try {
      const params = { page, page_size: PAGE_SIZE };
      if (statusTab) params.status = statusTab;
      const result = await invoiceService.list(params);
      setData(result);

      const hasActive = result.invoices.some(
        (inv) => inv.status === "pending" || inv.status === "processing"
      );
      clearInterval(autoRefreshRef.current);
      if (hasActive) {
        autoRefreshRef.current = setInterval(() => load(true), 5000);
      }
    } finally {
      if (!silent) setLoading(false);
    }
  }, [page, statusTab]);

  useEffect(() => {
    load();
    return () => clearInterval(autoRefreshRef.current);
  }, [load]);

  const handleDelete = async (id) => {
    if (!confirm("Delete this invoice? This action cannot be undone.")) return;
    try {
      await invoiceService.delete(id);
      toast.success("Invoice deleted.");
      load();
    } catch {
      toast.error("Failed to delete invoice.");
    }
  };

  const handleExport = async () => {
    setExporting(true);
    try {
      await exportService.csv(statusTab || undefined);
      toast.success("CSV download started.");
    } catch {
      toast.error("Export failed.");
    } finally {
      setExporting(false);
    }
  };

  const filtered = data.invoices.filter((inv) => {
    if (!search) return true;
    const q = search.toLowerCase();
    return (
      inv.original_filename.toLowerCase().includes(q) ||
      inv.extracted_data?.invoice_number?.toLowerCase().includes(q) ||
      inv.extracted_data?.vendor?.name?.toLowerCase().includes(q)
    );
  });

  const totalPages = Math.ceil(data.total / PAGE_SIZE);
  const hasActive  = data.invoices.some(
    (inv) => inv.status === "pending" || inv.status === "processing"
  );

  return (
    <div className="space-y-5">

      {/* Header */}
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-2xl font-bold text-white">Invoices</h1>
          <p className="text-gray-400 mt-1 text-sm">{data.total} invoices total</p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => load()}
            title="Refresh"
            className={`p-2 rounded-xl border border-gray-700 text-gray-400 hover:text-white hover:border-gray-500 transition-colors ${hasActive ? "text-blue-400 border-blue-500/40" : ""}`}
          >
            <RefreshCw size={16} className={hasActive ? "animate-spin" : ""} />
          </button>
          <button
            onClick={handleExport}
            disabled={exporting}
            className="flex items-center gap-2 px-3 py-2 bg-gray-700 hover:bg-gray-600 disabled:opacity-50
              text-white text-sm font-medium rounded-xl border border-gray-600 transition-colors"
          >
            <Download size={14} />
            {exporting ? "Exporting..." : "Export CSV"}
          </button>
          <div className="relative">
            <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
            <input
              className="bg-gray-800 text-white text-sm rounded-xl pl-9 pr-4 py-2
                border border-gray-700 focus:outline-none focus:border-blue-500 w-56 transition-colors"
              placeholder="Search invoices..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
        </div>
      </div>

      {/* Status Tabs */}
      <div className="flex gap-1 bg-gray-800/60 border border-gray-700/50 rounded-xl p-1 w-fit">
        {STATUS_TABS.map(({ key, label }) => (
          <button
            key={String(key)}
            onClick={() => { setStatusTab(key); setPage(1); }}
            className={`px-3 py-1.5 text-sm rounded-lg font-medium transition-colors ${
              statusTab === key
                ? "bg-blue-600 text-white"
                : "text-gray-400 hover:text-white hover:bg-gray-700"
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {/* Table */}
      <div className="bg-gray-800/60 border border-gray-700/50 rounded-2xl overflow-hidden">
        {loading ? (
          <div className="flex items-center justify-center h-44">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500" />
          </div>
        ) : filtered.length === 0 ? (
          <div className="text-center py-16 text-gray-400">
            <FileText size={40} className="mx-auto mb-3 opacity-25" />
            <p className="font-medium">No invoices found</p>
            <p className="text-sm mt-1 text-gray-500">
              {search ? "Try a different search term." : "Upload your first invoice to get started."}
            </p>
          </div>
        ) : (
          <table className="w-full">
            <thead>
              <tr className="text-xs text-gray-400 uppercase tracking-wider border-b border-gray-700/60 bg-gray-800/40">
                <th className="text-left py-3 px-4">File</th>
                <th className="text-left py-3 px-4">Invoice #</th>
                <th className="text-left py-3 px-4">Vendor</th>
                <th className="text-left py-3 px-4">Amount</th>
                <th className="text-left py-3 px-4">Uploaded</th>
                <th className="text-left py-3 px-4">Status</th>
                <th className="py-3 px-4"></th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((inv) => (
                <InvoiceRow key={inv.id} invoice={inv} onDelete={handleDelete} />
              ))}
            </tbody>
          </table>
        )}
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex items-center justify-between text-sm">
          <p className="text-gray-400">
            Page {page} of {totalPages} — {data.total} total
          </p>
          <div className="flex gap-2">
            <button
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              disabled={page === 1}
              className="px-3 py-1.5 rounded-lg bg-gray-800 border border-gray-700
                text-gray-300 disabled:opacity-40 hover:bg-gray-700 transition-colors"
            >
              Prev
            </button>
            <button
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              disabled={page === totalPages}
              className="px-3 py-1.5 rounded-lg bg-gray-800 border border-gray-700
                text-gray-300 disabled:opacity-40 hover:bg-gray-700 transition-colors"
            >
              Next
            </button>
          </div>
        </div>
      )}

    </div>
  );
}
