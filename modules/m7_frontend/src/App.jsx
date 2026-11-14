import { useState, useEffect } from 'react'
import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom'
import { Toaster } from 'react-hot-toast'
import { Pill, Wifi, WifiOff, AlertTriangle, Sun, Moon } from 'lucide-react'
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

function Navbar({ apiOnline, alerts, darkMode, setDarkMode }) {
  const expiry   = alerts?.expiry?.total    || 0
  const lowStock = alerts?.low_stock?.total || 0

  return (
    <header className="bg-white dark:bg-slate-900 border-b border-slate-200 dark:border-slate-800 sticky top-0 z-40 shadow-sm transition-colors duration-200">
      <div className="max-w-6xl mx-auto px-6">
        <div className="flex items-center justify-between h-14">

          {/* Logo */}
          <div className="flex items-center gap-2 shrink-0">
            <Pill className="text-indigo-500 w-5 h-5" />
            <span className="font-bold text-slate-800 dark:text-slate-100 text-base">PharmAI</span>
            <span className="text-xs text-slate-500 dark:text-slate-400 hidden sm:block">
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
                     ? 'bg-indigo-50 dark:bg-indigo-950/60 text-indigo-600 dark:text-indigo-400 border border-indigo-100 dark:border-indigo-800'
                     : 'text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:hover:text-slate-100 hover:bg-slate-100 dark:hover:bg-slate-800'
                   }`
                }
              >
                {label}
              </NavLink>
            ))}
          </nav>

          {/* Status indicators + Dark mode toggle */}
          <div className="flex items-center gap-2 shrink-0">
            {expiry > 0 && (
              <div className="flex items-center gap-1 px-2 py-1 rounded-lg text-xs
                              bg-amber-50 dark:bg-amber-950/50 text-amber-600 dark:text-amber-400 border border-amber-100 dark:border-amber-800">
                <AlertTriangle className="w-3 h-3" />
                {expiry} expiring
              </div>
            )}
            {lowStock > 0 && (
              <div className="flex items-center gap-1 px-2 py-1 rounded-lg text-xs
                              bg-amber-50 dark:bg-amber-950/50 text-amber-600 dark:text-amber-400 border border-amber-100 dark:border-amber-800">
                <AlertTriangle className="w-3 h-3" />
                {lowStock} low stock
              </div>
            )}
            
            {/* Online / Offline status */}
            <div className={`flex items-center gap-1 px-2 py-1 rounded-lg text-xs font-medium transition-colors
              ${apiOnline
                ? 'bg-emerald-50 dark:bg-emerald-950/50 text-emerald-600 dark:text-emerald-400 border border-emerald-100 dark:border-emerald-800'
                : 'bg-red-50 dark:bg-red-950/50 text-red-500 dark:text-red-400 border border-red-100 dark:border-red-800'}`}>
              {apiOnline
                ? <><Wifi className="w-3 h-3" /> Online</>
                : <><WifiOff className="w-3 h-3" /> Offline</>
              }
            </div>

            {/* Dark Mode Toggle Button */}
            <button
              onClick={() => setDarkMode(prev => !prev)}
              title={darkMode ? "Switch to Light Mode" : "Switch to Dark Mode"}
              aria-label={darkMode ? "Switch to Light Mode" : "Switch to Dark Mode"}
              className="p-1.5 rounded-lg border text-slate-500 hover:text-slate-800 hover:bg-slate-100 
                         dark:text-slate-400 dark:hover:text-slate-100 dark:hover:bg-slate-800 
                         border-slate-200 dark:border-slate-700 transition-all duration-150 cursor-pointer"
            >
              {darkMode ? (
                <Sun className="w-4 h-4 text-amber-400" />
              ) : (
                <Moon className="w-4 h-4 text-slate-600" />
              )}
            </button>
          </div>

        </div>
      </div>
    </header>
  )
}

function AppInner() {
  const [apiOnline, setApiOnline] = useState(false)
  const [alerts,    setAlerts]    = useState(null)
  const [darkMode,  setDarkMode]  = useState(() => {
    const saved = localStorage.getItem('pharmai_theme')
    if (saved) return saved === 'dark'
    return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches
  })

  // Synchronize documentElement class and localStorage whenever darkMode changes
  useEffect(() => {
    if (darkMode) {
      document.documentElement.classList.add('dark')
      localStorage.setItem('pharmai_theme', 'dark')
    } else {
      document.documentElement.classList.remove('dark')
      localStorage.setItem('pharmai_theme', 'light')
    }
  }, [darkMode])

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
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 text-slate-800 dark:text-slate-100 transition-colors duration-200">
      <Navbar
        apiOnline={apiOnline}
        alerts={alerts}
        darkMode={darkMode}
        setDarkMode={setDarkMode}
      />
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
            background:   darkMode ? '#1e293b' : '#ffffff',
            color:        darkMode ? '#f8fafc' : '#1e293b',
            border:       darkMode ? '1px solid #334155' : '1px solid #e2e8f0',
            borderRadius: '10px',
            fontSize:     '13px',
            boxShadow:    darkMode ? '0 4px 12px rgba(0,0,0,0.4)' : '0 4px 12px rgba(0,0,0,0.08)',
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
