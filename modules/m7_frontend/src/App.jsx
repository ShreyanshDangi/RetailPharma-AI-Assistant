import { useState, useEffect } from 'react'
import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom'
import { Toaster } from 'react-hot-toast'
import { Pill, Wifi, WifiOff, AlertTriangle } from 'lucide-react'
import { checkHealth, getAlerts } from './api'
import SearchMedicine   from './pages/SearchMedicine'
import Inventory        from './pages/Inventory'
import OrderMedicine    from './pages/OrderMedicine'
import Prescription     from './pages/Prescription'
import OrderHistory     from './pages/OrderHistory'

const NAV = [
  { path: '/',             label: '🔍 Search'       },
  { path: '/inventory',    label: '📦 Inventory'    },
  { path: '/order',        label: '🤖 Order'        },
  { path: '/prescription', label: '📋 Prescription' },
  { path: '/history',      label: '📜 History'      },
]

function Navbar({ apiOnline, alerts }) {
  const expiry   = alerts?.expiry?.total    || 0
  const lowStock = alerts?.low_stock?.total || 0

  return (
    <header className="bg-white border-b border-slate-200 sticky top-0 z-40 shadow-sm">
      <div className="max-w-6xl mx-auto px-6">
        <div className="flex items-center justify-between h-14">

          {/* Logo */}
          <div className="flex items-center gap-2 shrink-0">
            <Pill className="text-indigo-500 w-5 h-5" />
            <span className="font-bold text-slate-800 text-base">PharmAI</span>
            <span className="text-xs text-slate-500 hidden sm:block">
              AI-powered Medicine Retailer
            </span>
          </div>

          {/* Nav links */}
          <nav className="flex items-center gap-1">
            {NAV.map(({ path, label }) => (
              <NavLink
                key={path}
                to={path}
                end={path === '/'}
                className={({ isActive }) =>
                  `px-3 py-1.5 rounded-lg text-sm font-medium transition-all duration-150
                   ${isActive
                     ? 'bg-indigo-50 text-indigo-600 border border-indigo-100'
                     : 'text-slate-500 hover:text-slate-800 hover:bg-slate-100'
                   }`
                }
              >
                {label}
              </NavLink>
            ))}
          </nav>

          {/* Status indicators */}
          <div className="flex items-center gap-2 shrink-0">
            {expiry > 0 && (
              <div className="flex items-center gap-1 px-2 py-1 rounded-lg text-xs
                              bg-amber-50 text-amber-600 border border-amber-100">
                <AlertTriangle className="w-3 h-3" />
                {expiry} expiring
              </div>
            )}
            {lowStock > 0 && (
              <div className="flex items-center gap-1 px-2 py-1 rounded-lg text-xs
                              bg-amber-50 text-amber-600 border border-amber-100">
                <AlertTriangle className="w-3 h-3" />
                {lowStock} low stock
              </div>
            )}
            <div className={`flex items-center gap-1 px-2 py-1 rounded-lg text-xs font-medium
              ${apiOnline
                ? 'bg-emerald-50 text-emerald-600 border border-emerald-100'
                : 'bg-red-50 text-red-500 border border-red-100'}`}>
              {apiOnline
                ? <><Wifi className="w-3 h-3" /> Online</>
                : <><WifiOff className="w-3 h-3" /> Offline</>
              }
            </div>
          </div>

        </div>
      </div>
    </header>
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
    <div className="min-h-screen bg-slate-50">
      <Navbar apiOnline={apiOnline} alerts={alerts} />
      <main className="max-w-5xl mx-auto px-6 py-6">
        <Routes>
          <Route path="/"             element={<SearchMedicine />} />
          <Route path="/inventory"    element={<Inventory />} />
          <Route path="/order"        element={<OrderMedicine />} />
          <Route path="/prescription" element={<Prescription />} />
          <Route path="/history"      element={<OrderHistory />} />
        </Routes>
      </main>
      <Toaster
        position="top-right"
        toastOptions={{
          style: {
            background:   '#ffffff',
            color:        '#1e293b',
            border:       '1px solid #e2e8f0',
            borderRadius: '10px',
            fontSize:     '13px',
            boxShadow:    '0 4px 12px rgba(0,0,0,0.08)',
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
