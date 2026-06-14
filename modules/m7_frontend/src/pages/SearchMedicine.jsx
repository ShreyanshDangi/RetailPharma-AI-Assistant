import { useState, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { Search, ShoppingCart, ChevronDown, ChevronUp } from 'lucide-react'
import { searchMedicines, checkStock, scheduleColor, formatINR } from '../api'
import toast from 'react-hot-toast'

const EXAMPLES = ['paracetamol', 'azithromycin 500', 'diabetes metformin', 'blood pressure', 'Micro Labs']

export default function SearchMedicine() {
  const [query,   setQuery]   = useState('')
  const [results, setResults] = useState([])
  const [loading, setLoading] = useState(false)
  const [stocks,  setStocks]  = useState({})
  const [expanded, setExpanded] = useState(null)
  const navigate = useNavigate()

  const doSearch = useCallback(async (q) => {
    if (!q.trim()) return
    setLoading(true)
    setResults([])
    setStocks({})
    try {
      const res = await searchMedicines(q, 5)
      const meds = res.data.results || []
      setResults(meds)

      // Auto check stock for every result
      const stockMap = {}
      await Promise.all(
        meds.map(async (med) => {
          try {
            const s = await checkStock(med.brand_name)
            stockMap[med.medicine_id] = s.data
          } catch {
            stockMap[med.medicine_id] = { found: false, quantity: 0 }
          }
        })
      )
      setStocks(stockMap)
    } catch {
      toast.error('Search failed. Is the API server running?')
    } finally {
      setLoading(false)
    }
  }, [])

  const handleSubmit = (e) => {
    e.preventDefault()
    doSearch(query)
  }

  const handleExample = (ex) => {
    setQuery(ex)
    doSearch(ex)
  }

  const handleOrder = (brandName) => {
    navigate('/order', { state: { medicine: brandName } })
  }

  return (
    <div className="fade-in">
      <h1 className="text-2xl font-bold text-white mb-1">🔍 Search Medicine</h1>
      <p className="text-sm text-slate-400 mb-6">
        Search by brand name, salt composition, manufacturer, or use case
      </p>

      {/* Search bar */}
      <form onSubmit={handleSubmit} className="flex gap-2 mb-4">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-500" />
          <input
            className="input pl-9"
            placeholder="e.g. paracetamol, azithromycin 500, Micro Labs..."
            value={query}
            onChange={e => setQuery(e.target.value)}
            autoFocus
          />
        </div>
        <button type="submit" className="btn-primary px-5" disabled={loading}>
          {loading ? 'Searching...' : 'Search'}
        </button>
      </form>

      {/* Quick examples */}
      {results.length === 0 && !loading && (
        <>
          <p className="text-xs text-slate-500 mb-2">Quick searches:</p>
          <div className="flex flex-wrap gap-2 mb-8">
            {EXAMPLES.map(ex => (
              <button
                key={ex}
                onClick={() => handleExample(ex)}
                className="badge-gray cursor-pointer hover:bg-surface-700 
                           transition-colors duration-150 text-xs px-3 py-1"
              >
                {ex}
              </button>
            ))}
          </div>
          <div className="card text-center py-12">
            <Search className="w-10 h-10 text-slate-600 mx-auto mb-3" />
            <p className="text-slate-400 text-sm">
              Search across 11,498 medicines
            </p>
          </div>
        </>
      )}

      {/* Loading skeleton */}
      {loading && (
        <div className="space-y-3">
          {[1,2,3].map(i => (
            <div key={i} className="card animate-pulse">
              <div className="h-4 bg-surface-800 rounded w-1/3 mb-2" />
              <div className="h-3 bg-surface-800 rounded w-1/2 mb-2" />
              <div className="h-3 bg-surface-800 rounded w-1/4" />
            </div>
          ))}
        </div>
      )}

      {/* Results */}
      {!loading && results.length > 0 && (
        <>
          <p className="text-xs text-slate-500 mb-3">
            {results.length} results for <span className="text-slate-300">"{query}"</span>
          </p>
          <div className="space-y-3">
            {results.map((med) => {
              const stock = stocks[med.medicine_id]
              const isOpen = expanded === med.medicine_id
              return (
                <div key={med.medicine_id} className="card hover:border-surface-700 transition-colors">
                  <div className="flex items-start justify-between gap-4">
                    <div className="flex-1 min-w-0">
                      {/* Name + score */}
                      <div className="flex items-center gap-2 flex-wrap mb-1">
                        <h3 className="font-semibold text-white text-sm">
                          {med.brand_name}
                        </h3>
                        <span className="text-xs text-slate-500 font-mono">
                          {med.similarity_score?.toFixed(1)}% match
                        </span>
                      </div>

                      {/* Salt + manufacturer */}
                      <p className="text-xs text-slate-400 mb-1">
                        💊 {med.salt_composition}
                      </p>
                      <p className="text-xs text-slate-400 mb-2">
                        🏭 {med.manufacturer}
                      </p>

                      {/* Badges */}
                      <div className="flex items-center gap-2 flex-wrap mb-3">
                        <span className={scheduleColor(med.schedule_type)}>
                          {med.schedule_type}
                        </span>
                        <span className="badge-gray">{med.category}</span>
                      </div>

                      {/* Stock status — auto shown */}
                      {stock ? (
                        stock.is_expired ? (
                          <span className="badge-red">🔴 In stock but EXPIRED</span>
                        ) : stock.found ? (
                          <span className="badge-green">
                            ✅ In stock — {stock.quantity} units
                          </span>
                        ) : (
                          <span className="badge-red">❌ Not in your stock</span>
                        )
                      ) : (
                        <span className="badge-gray pulse">Checking stock...</span>
                      )}
                    </div>

                    {/* Actions */}
                    <div className="flex flex-col gap-2 shrink-0">
                      <button
                        onClick={() => handleOrder(med.brand_name)}
                        className="btn-primary flex items-center gap-1.5 text-xs px-3 py-1.5"
                      >
                        <ShoppingCart className="w-3.5 h-3.5" />
                        Order
                      </button>
                      <button
                        onClick={() => setExpanded(isOpen ? null : med.medicine_id)}
                        className="btn-secondary flex items-center gap-1 text-xs px-3 py-1.5"
                      >
                        Uses
                        {isOpen
                          ? <ChevronUp className="w-3 h-3" />
                          : <ChevronDown className="w-3 h-3" />
                        }
                      </button>
                    </div>
                  </div>

                  {/* Uses expander */}
                  {isOpen && (
                    <div className="mt-3 pt-3 border-t border-surface-800 
                                    text-xs text-slate-400 leading-relaxed fade-in">
                      <span className="text-slate-500 font-medium">Uses: </span>
                      {med.uses || 'No information available.'}
                    </div>
                  )}
                </div>
              )
            })}
          </div>
        </>
      )}
    </div>
  )
}
