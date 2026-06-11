import { BrowserRouter, Routes, Route, NavLink } from "react-router-dom";
import { LayoutDashboard, FileText, Upload } from "lucide-react";
import { ToastProvider } from "./components/ui/Toast";
import DashboardPage from "./pages/DashboardPage";
import InvoicesPage from "./pages/InvoicesPage";
import UploadPage from "./pages/UploadPage";

const NAV_ITEMS = [
  { to: "/",         label: "Dashboard", icon: LayoutDashboard },
  { to: "/invoices", label: "Invoices",  icon: FileText },
  { to: "/upload",   label: "Upload",    icon: Upload },
];

function Sidebar() {
  return (
    <aside className="w-56 min-h-screen bg-gray-900 border-r border-gray-800/80 flex flex-col py-5 px-3">
      {/* Logo */}
      <div className="flex items-center gap-3 px-2 mb-7">
        <div className="w-9 h-9 bg-gradient-to-br from-blue-500 to-blue-700 rounded-xl flex items-center justify-center shadow-lg shadow-blue-900/40">
          <FileText size={17} className="text-white" />
        </div>
        <div>
          <span className="text-[15px] font-bold text-white tracking-tight leading-none">DocuMind</span>
          <p className="text-[10px] text-gray-500 mt-0.5 leading-none">Invoice Intelligence</p>
        </div>
      </div>

      <p className="text-[10px] font-semibold text-gray-600 uppercase tracking-widest px-3 mb-2">Menu</p>

      <nav className="flex flex-col gap-0.5">
        {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === "/"}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all ${
                isActive
                  ? "bg-blue-600 text-white shadow-md shadow-blue-900/30"
                  : "text-gray-400 hover:bg-gray-800 hover:text-gray-200"
              }`
            }
          >
            <Icon size={17} />
            {label}
          </NavLink>
        ))}
      </nav>

      <div className="mt-auto px-2 pt-5 border-t border-gray-800/80">
        <p className="text-[11px] text-gray-600 font-medium">v1.0.0</p>
        <p className="text-[10px] text-gray-700 mt-0.5">OCR · NLP · Analytics</p>
      </div>
    </aside>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <ToastProvider>
        <div className="flex min-h-screen bg-gray-950 text-white">
          <Sidebar />
          <main className="flex-1 p-8 overflow-auto">
            <Routes>
              <Route path="/"         element={<DashboardPage />} />
              <Route path="/invoices" element={<InvoicesPage />} />
              <Route path="/upload"   element={<UploadPage />} />
            </Routes>
          </main>
        </div>
      </ToastProvider>
    </BrowserRouter>
  );
}
