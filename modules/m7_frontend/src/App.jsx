import { useState, useEffect } from 'react'
import { BrowserRouter, Routes, Route, NavLink, useNavigate } from 'react-router-dom'
import { Toaster } from 'react-hot-toast'
import {
  Search, Package, Bot, FileText, History,
  Pill, Wifi, WifiOff, AlertTriangle, ChevronDown
} from 'lucide-react'
import { checkHealth, getAlerts } from './api'
import SearchMedicine  from './pages/SearchMedicine'
import Inventory       from './pages/Inventory'
import OrderMedicine   from './pages/OrderMedicine'
import Prescription    from './pages/Prescription'
import OrderHistory    from './pages/OrderHistory'

const NAV = [
  { path: '/',            label: 'Search Medicine',  icon: Search  },
  { path: '/inventory',   label: 'My Inventory',     icon: Package },
  { path: '/order',       label: 'Order Medicine',   icon: Bot     },
  { path: '/prescription',label: 'Prescription',     icon: FileText},
  { path: '/history',     label: 'Order History',    icon: History },
]

function Sidebar({ apiOnline, alerts }) {
  const expiry   = alerts?.expiry?.total   || 0
  const lowStock = alerts?.low_stock?.total || 0

  return (
    <aside className="w-56 shrink-0 bg-surface-900 border-r border-surface-800
                      flex flex-col h-screen sticky top-0 overflow-y-auto">
      {/* Logo */}
      <div className="px-5 py-5 border-b border-surface-800">
        <div className="flex items-center gap-2">
          <Pill className="text-primary-500 w-5 h-5" />
          <span className="font-bold text-base text-white">PharmAI</span>
        </div>
        <p className="text-xs text-slate-500 mt-0.5">AI-powered Medicine Retailer</p>
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-3 py-4 space-y-1">
        {NAV.map(({ path, label, icon: Icon }) => (
          <NavLink
            key={path}
            to={path}
            end={path === '/'}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium
               transition-all duration-150 cursor-pointer
               ${isActive
                 ? 'bg-primary-500/15 text-primary-400 border border-primary-500/20'
                 : 'text-slate-400 hover:text-slate-200 hover:bg-surface-800'
               }`
            }
          >
            <Icon className="w-4 h-4 shrink-0" />
            {label}
          </NavLink>
        ))}
      </nav>

      {/* Status section */}
      <div className="px-3 pb-4 space-y-2 border-t border-surface-800 pt-3">
        {/* API status */}
        <div className={`flex items-center gap-2 px-3 py-2 rounded-lg text-xs font-medium
                        ${apiOnline
                          ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20'
                          : 'bg-red-500/10 text-red-400 border border-red-500/20'}`}>
          {apiOnline
            ? <><Wifi className="w-3 h-3" /> API server: online</>
            : <><WifiOff className="w-3 h-3" /> API server: offline</>
          }
        </div>

        {/* Alerts */}
        {expiry > 0 && (
          <div className="flex items-center gap-2 px-3 py-2 rounded-lg text-xs
                          bg-amber-500/10 text-amber-400 border border-amber-500/20">
            <AlertTriangle className="w-3 h-3 shrink-0" />
            {expiry} medicine(s) expiring soon
          </div>
        )}
        {lowStock > 0 && (
          <div className="flex items-center gap-2 px-3 py-2 rounded-lg text-xs
                          bg-amber-500/10 text-amber-400 border border-amber-500/20">
            <AlertTriangle className="w-3 h-3 shrink-0" />
            {lowStock} medicine(s) low on stock
          </div>
        )}

        <p className="text-xs text-slate-600 px-3">
          v1.0 · LangGraph + Gemini
        </p>
      </div>
    </aside>
  )
}

function AppInner() {
  const [apiOnline, setApiOnline] = useState(false)
  const [alerts,    setAlerts]    = useState(null)

  useEffect(() => {
    const check = async () => {
      try {
        await checkHealth()
        setApiOnline(true)
        const res = await getAlerts()
        setAlerts(res.data)
      } catch {
        setApiOnline(false)
      }
    }
    check()
    const interval = setInterval(check, 15000)
    return () => clearInterval(interval)
  }, [])

  return (
    <div className="flex min-h-screen bg-surface-950">
      <Sidebar apiOnline={apiOnline} alerts={alerts} />

      <main className="flex-1 overflow-auto">
        <div className="max-w-5xl mx-auto px-6 py-6">
          <Routes>
            <Route path="/"             element={<SearchMedicine />} />
            <Route path="/inventory"    element={<Inventory />} />
            <Route path="/order"        element={<OrderMedicine />} />
            <Route path="/prescription" element={<Prescription />} />
            <Route path="/history"      element={<OrderHistory />} />
          </Routes>
        </div>
      </main>

      <Toaster
        position="top-right"
        toastOptions={{
          style: {
            background: '#1e293b',
            color: '#f1f5f9',
            border: '1px solid #334155',
            borderRadius: '10px',
            fontSize: '13px',
          },
        }}
      />
    </div>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <AppInner />
    </BrowserRouter>
  )
}
