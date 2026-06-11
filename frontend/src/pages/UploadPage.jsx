import { useState, useCallback, useEffect, useRef } from "react";
import { useDropzone } from "react-dropzone";
import { useNavigate } from "react-router-dom";
import {
  Upload, CheckCircle, AlertCircle, FileText,
  Loader, ArrowRight, X, Info,
} from "lucide-react";
import { uploadService, invoiceService } from "../services/api";
import { useToast } from "../components/ui/Toast";

const ACCEPTED = {
  "application/pdf": [".pdf"],
  "image/*": [".png", ".jpg", ".jpeg", ".tiff"],
};

function formatBytes(bytes) {
  if (bytes < 1024)         return `${bytes} B`;
  if (bytes < 1024 * 1024)  return `${(bytes / 1024).toFixed(0)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function ProgressBar({ value, color = "bg-blue-500" }) {
  return (
    <div className="w-full bg-gray-700 rounded-full h-1.5 mt-2">
      <div
        className={`h-1.5 rounded-full transition-all duration-300 ${color}`}
        style={{ width: `${Math.min(value, 100)}%` }}
      />
    </div>
  );
}

function ExtractedPreview({ data }) {
  if (!data) return null;
  const d = data;
  const confidence = ((d.extraction_confidence || 0) * 100).toFixed(0);
  const confColor = d.extraction_confidence >= 0.8 ? "text-green-400" : d.extraction_confidence >= 0.5 ? "text-yellow-400" : "text-red-400";

  return (
    <div className="mt-3 border border-gray-600/40 rounded-xl p-3 bg-gray-700/20 space-y-2.5 text-xs">
      <p className="text-gray-400 uppercase tracking-wider text-xs font-semibold">Extracted Data</p>
      <div className="grid grid-cols-2 gap-x-4 gap-y-1.5">
        {[
          ["Invoice #",  d.invoice_number],
          ["Vendor",     d.vendor?.name],
          ["Buyer",      d.buyer?.name],
          ["Date",       d.dates?.issued],
          ["Due",        d.dates?.due],
          ["Total",      d.amounts?.total != null ? `${d.amounts?.currency || "IDR"} ${Number(d.amounts.total).toLocaleString("id-ID")}` : null],
          ["Tax",        d.amounts?.tax != null ? Number(d.amounts.tax).toLocaleString("id-ID") : null],
          ["NPWP",       d.vendor?.tax_id],
        ].map(([label, value]) =>
          value ? (
            <div key={label}>
              <span className="text-gray-500">{label}: </span>
              <span className="text-gray-200">{value}</span>
            </div>
          ) : null
        )}
      </div>
      {d.line_items?.length > 0 && (
        <p className="text-gray-400">{d.line_items.length} line item(s) extracted</p>
      )}
      <p className={`font-semibold ${confColor}`}>
        Confidence: {confidence}%
      </p>
    </div>
  );
}

function UploadCard({ item, onRemove, onViewInvoices }) {
  const statusIcon = {
    uploading:  <Loader size={15} className="text-blue-400 animate-spin" />,
    pending:    <Loader size={15} className="text-yellow-400 animate-spin" />,
    processing: <Loader size={15} className="text-blue-400 animate-spin" />,
    completed:  <CheckCircle size={15} className="text-green-400" />,
    failed:     <AlertCircle size={15} className="text-red-400" />,
    error:      <AlertCircle size={15} className="text-red-400" />,
  };

  const barColor = {
    uploading:  "bg-blue-500",
    pending:    "bg-yellow-500",
    processing: "bg-blue-500",
    completed:  "bg-green-500",
    failed:     "bg-red-500",
    error:      "bg-red-500",
  };

  const statusLabel = {
    uploading:  "Uploading...",
    pending:    "Queued for processing...",
    processing: "Extracting data...",
    completed:  "Extraction complete",
    failed:     "Processing failed",
    error:      "Upload failed",
  };

  return (
    <div className="bg-gray-800/60 border border-gray-700/50 rounded-2xl p-4">
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-2 min-w-0 flex-1">
          <FileText size={15} className="text-gray-400 flex-shrink-0 mt-0.5" />
          <div className="min-w-0">
            <p className="text-sm text-white truncate">{item.name}</p>
            <p className="text-xs text-gray-500">{formatBytes(item.size)}</p>
          </div>
        </div>
        <div className="flex items-center gap-2 flex-shrink-0">
          {statusIcon[item.status]}
          <button
            onClick={() => onRemove(item.id)}
            className="text-gray-500 hover:text-gray-300 transition-colors"
          >
            <X size={14} />
          </button>
        </div>
      </div>

      <div className="mt-2">
        <p className="text-xs text-gray-400">{statusLabel[item.status] || item.status}</p>
      </div>

      {(item.status === "uploading" || item.status === "processing") && (
        <ProgressBar value={item.progress || 0} color={barColor[item.status]} />
      )}

      {item.status === "completed" && item.progress === 100 && (
        <ProgressBar value={100} color="bg-green-500" />
      )}

      {item.error && (
        <p className="text-xs text-red-400 mt-1.5">{item.error}</p>
      )}

      {item.invoice_id && (
        <p className="text-xs text-gray-500 mt-1.5 font-mono">
          ID: {item.invoice_id}
        </p>
      )}

      {/* Extracted preview when done */}
      {item.status === "completed" && item.extractedData && (
        <ExtractedPreview data={item.extractedData} />
      )}

      {/* Actions */}
      {(item.status === "completed" || item.status === "failed") && (
        <div className="mt-3">
          <button
            onClick={onViewInvoices}
            className="flex items-center gap-1.5 text-xs text-blue-400 hover:text-blue-300 transition-colors"
          >
            View in Invoices <ArrowRight size={12} />
          </button>
        </div>
      )}
    </div>
  );
}

// ── Main Page ─────────────────────────────────────────────────────────────────

export default function UploadPage() {
  const toast    = useToast();
  const navigate = useNavigate();
  const [uploads, setUploads] = useState([]);

  const updateItem = useCallback((id, patch) => {
    setUploads((prev) => prev.map((u) => (u.id === id ? { ...u, ...patch } : u)));
  }, []);

  // Poll processing status for pending/processing uploads
  useEffect(() => {
    const needsPolling = uploads.filter(
      (u) => (u.status === "pending" || u.status === "processing") && u.invoice_id
    );
    if (!needsPolling.length) return;

    const timer = setInterval(async () => {
      for (const item of needsPolling) {
        try {
          const inv = await invoiceService.get(item.invoice_id);
          if (inv.status === "completed") {
            updateItem(item.id, {
              status: "completed",
              progress: 100,
              extractedData: inv.extracted_data,
            });
            toast.success(`"${item.name}" processed successfully.`);
          } else if (inv.status === "failed") {
            updateItem(item.id, {
              status: "failed",
              error: inv.error_message || "Processing failed",
            });
            toast.error(`"${item.name}" processing failed.`);
          } else {
            updateItem(item.id, { status: inv.status, progress: 60 });
          }
        } catch {
          // silent — keep polling
        }
      }
    }, 3000);

    return () => clearInterval(timer);
  }, [uploads, updateItem, toast]);

  const onDrop = useCallback(async (acceptedFiles) => {
    for (const file of acceptedFiles) {
      const id = `${Date.now()}-${Math.random().toString(36).slice(2)}`;

      setUploads((prev) => [
        { id, name: file.name, size: file.size, status: "uploading", progress: 0 },
        ...prev,
      ]);

      try {
        const result = await uploadService.upload(file, (pct) => {
          updateItem(id, { progress: pct });
        });
        updateItem(id, {
          status:     "pending",
          invoice_id: result.invoice_id,
          progress:   20,
        });
        toast.info(`"${file.name}" uploaded. Processing started...`);
      } catch (err) {
        updateItem(id, {
          status: "error",
          error: err.response?.data?.detail || err.message,
        });
        toast.error(`Failed to upload "${file.name}".`);
      }
    }
  }, [updateItem, toast]);

  const { getRootProps, getInputProps, isDragActive, isDragReject } = useDropzone({
    onDrop,
    accept: ACCEPTED,
    maxSize: 20 * 1024 * 1024,
    onDropRejected: (files) => {
      files.forEach(({ file, errors }) => {
        const msg = errors[0]?.code === "file-too-large"
          ? `"${file.name}" exceeds 20 MB limit.`
          : `"${file.name}" is not a supported file type.`;
        toast.error(msg);
      });
    },
  });

  const removeItem = (id) => {
    setUploads((prev) => prev.filter((u) => u.id !== id));
  };

  const completedCount = uploads.filter((u) => u.status === "completed").length;

  return (
    <div className="max-w-2xl space-y-6">

      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-white">Upload Invoice</h1>
        <p className="text-gray-400 mt-1 text-sm">
          Supports PDF, PNG, JPG, TIFF — up to 20 MB per file. Multiple files accepted.
        </p>
      </div>

      {/* Drop Zone */}
      <div
        {...getRootProps()}
        className={`border-2 border-dashed rounded-2xl p-12 text-center cursor-pointer transition-all ${
          isDragReject
            ? "border-red-500   bg-red-500/5"
            : isDragActive
            ? "border-blue-500  bg-blue-500/5 scale-[1.01]"
            : "border-gray-600 hover:border-gray-400 hover:bg-gray-800/30"
        }`}
      >
        <input {...getInputProps()} />
        <div className="flex flex-col items-center gap-3">
          <div className={`p-4 rounded-full ${isDragActive ? "bg-blue-500/20" : "bg-gray-800"}`}>
            <Upload size={28} className={isDragActive ? "text-blue-400" : "text-gray-400"} />
          </div>
          {isDragReject ? (
            <p className="text-red-400 font-medium">Unsupported file type</p>
          ) : isDragActive ? (
            <p className="text-blue-400 font-semibold text-lg">Drop files here...</p>
          ) : (
            <>
              <p className="text-white font-semibold">Drag & drop invoices here</p>
              <p className="text-gray-400 text-sm">or click to browse</p>
            </>
          )}
          <div className="flex items-center gap-4 mt-1 text-xs text-gray-500">
            {["PDF", "PNG", "JPG", "TIFF"].map((f) => (
              <span key={f} className="bg-gray-800 border border-gray-700 rounded px-2 py-0.5">{f}</span>
            ))}
            <span>max 20 MB</span>
          </div>
        </div>
      </div>

      {/* Info banner */}
      <div className="flex items-start gap-3 bg-blue-500/10 border border-blue-500/20 rounded-xl p-3 text-sm">
        <Info size={15} className="text-blue-400 flex-shrink-0 mt-0.5" />
        <p className="text-blue-300 text-xs">
          Files are processed asynchronously. OCR + NLP extraction typically takes 5–30 seconds
          depending on file size and complexity.
        </p>
      </div>

      {/* Upload Queue */}
      {uploads.length > 0 && (
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-gray-300 uppercase tracking-wider">
              Queue ({uploads.length})
            </h2>
            {completedCount > 0 && (
              <button
                onClick={() => navigate("/invoices")}
                className="flex items-center gap-1.5 text-xs text-blue-400 hover:text-blue-300 transition-colors"
              >
                View all invoices <ArrowRight size={12} />
              </button>
            )}
          </div>
          {uploads.map((u) => (
            <UploadCard
              key={u.id}
              item={u}
              onRemove={removeItem}
              onViewInvoices={() => navigate("/invoices")}
            />
          ))}
        </div>
      )}

    </div>
  );
}
