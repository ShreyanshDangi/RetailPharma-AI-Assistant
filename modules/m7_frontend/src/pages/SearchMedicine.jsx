import { useState, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { Search, ShoppingCart, ChevronDown, ChevronUp } from 'lucide-react'
import { searchMedicines, checkStock, getInventory, scheduleColor } from '../api'
import toast from 'react-hot-toast'

const EXAMPLES = ['paracetamol', 'azithromycin 500', 'diabetes metformin', 'blood pressure', 'Micro Labs']

export default function SearchMedicine() {
  const [query,    setQuery]    = useState('')
  const [results,  setResults]  = useState([])
  const [loading,  setLoading]  = useState(false)
  const [stocks,   setStocks]   = useState({})
  const [expanded, setExpanded] = useState(null)
  const navigate = useNavigate()

  const doSearch = useCallback(async (q) => {
    if (!q.trim()) return
    setLoading(true)
    setResults([])
    setStocks({})
    try {
      // Step 1 — search inventory directly for exact/partial match
      const invRes = await getInventory()
      const invItems = invRes.data.items || []
      const qLower = q.toLowerCase()

      // Find inventory items matching the search query
      const invMatches = invItems.filter(item =>
        item.medicine_name.toLowerCase().includes(qLower) ||
        (item.salt_composition || '').toLowerCase().includes(qLower) ||
        (item.manufacturer || '').toLowerCase().includes(qLower)
      )

      // Step 2 — search ChromaDB for semantic results
      const chromaRes = await searchMedicines(q, 5)
      const chromaResults = chromaRes.data.results || []

      // Step 3 — build inventory result cards for direct inventory matches
      const invResultCards = invMatches.map(item => ({
        medicine_id:      `inv_${item.id}`,
        brand_name:       item.medicine_name,
        salt_composition: item.salt_composition || '',
        manufacturer:     item.manufacturer || '',
        schedule_type:    'INV',
        category:         'Your Inventory',
        similarity_score: 100,
        uses:             '',
        _fromInventory:   true,
        _invData:         item,
      }))

      // Step 4 — merge: inventory results first, then ChromaDB results
      // Remove ChromaDB duplicates that are already in inventory
      const invNames = new Set(invMatches.map(i => i.medicine_name.toLowerCase()))
      const filteredChroma = chromaResults.filter(
        m => !invNames.has(m.brand_name.toLowerCase())
      )

      const merged = [...invResultCards, ...filteredChroma]
      setResults(merged)

      // Step 5 — check stock for all results
      const stockMap = {}
      await Promise.all(
        merged.map(async (med) => {
          if (med._fromInventory) {
            // Already have inventory data
            stockMap[med.medicine_id] = {
              found:      med._invData.quantity > 0,
              quantity:   med._invData.quantity,
              is_expired: med._invData.expires_in_days < 0,
            }
          } else {
            try {
              const s = await checkStock(med.brand_name)
              stockMap[med.medicine_id] = s.data
            } catch {
              stockMap[med.medicine_id] = { found: false, quantity: 0 }
            }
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
      <h1 className="text-2xl font-bold text-slate-800 dark:text-slate-100 mb-1">🔍 Search Medicine</h1>
      <p className="text-sm text-slate-500 dark:text-slate-400 mb-6">
        Search by brand name, salt composition, manufacturer, or use case.
        Medicines from your inventory appear first.
      </p>

      {/* Search bar */}
      <form onSubmit={handleSubmit} className="flex gap-2 mb-4">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400 dark:text-slate-500" />
          <input
            className="input pl-9"
            placeholder="e.g. Dolo 650, paracetamol, Micro Labs..."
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
          <p className="text-xs text-slate-500 dark:text-slate-400 mb-2">Quick searches:</p>
          <div className="flex flex-wrap gap-2 mb-8">
            {EXAMPLES.map(ex => (
              <button key={ex} onClick={() => handleExample(ex)}
                className="badge-gray cursor-pointer hover:bg-slate-200 dark:hover:bg-slate-700 transition-colors text-xs px-3 py-1">
                {ex}
              </button>
            ))}
          </div>
          <div className="card text-center py-12">
            <Search className="w-10 h-10 text-slate-400 dark:text-slate-600 mx-auto mb-3" />
            <p className="text-slate-500 dark:text-slate-400 text-sm">
              Search across your inventory and 11,498 medicines
            </p>
          </div>
        </>
      )}

      {/* Loading skeleton */}
      {loading && (
        <div className="space-y-3">
          {[1,2,3].map(i => (
            <div key={i} className="card animate-pulse">
              <div className="h-4 bg-slate-200 dark:bg-slate-800 rounded w-1/3 mb-2" />
              <div className="h-3 bg-slate-200 dark:bg-slate-800 rounded w-1/2 mb-2" />
              <div className="h-3 bg-slate-200 dark:bg-slate-800 rounded w-1/4" />
            </div>
          ))}
        </div>
      )}

      {/* Results */}
      {!loading && results.length > 0 && (
        <>
          <p className="text-xs text-slate-500 dark:text-slate-400 mb-3">
            {results.length} results for <span className="text-slate-800 dark:text-slate-200 font-semibold">"{query}"</span>
            {results.some(r => r._fromInventory) && (
              <span className="text-emerald-500 dark:text-emerald-400 ml-2">
                · {results.filter(r => r._fromInventory).length} from your inventory
              </span>
            )}
          </p>
          <div className="space-y-3">
            {results.map((med) => {
              const stock  = stocks[med.medicine_id]
              const isOpen = expanded === med.medicine_id
              const isInv  = med._fromInventory

              return (
                <div key={med.medicine_id}
                  className={`card hover:border-slate-300 dark:hover:border-slate-700 transition-colors
                    ${isInv ? 'border-emerald-500/30 bg-emerald-500/5 dark:bg-emerald-500/10' : ''}`}>
                  <div className="flex items-start justify-between gap-4">
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 flex-wrap mb-1">
                        <h3 className="font-semibold text-slate-800 dark:text-slate-100 text-sm">
                          {med.brand_name}
                        </h3>
                        {isInv ? (
                          <span className="badge-green text-xs">📦 Your Inventory</span>
                        ) : (
                          <span className="text-xs text-slate-400 dark:text-slate-500 font-mono">
                            {med.similarity_score?.toFixed(1)}% match
                          </span>
                        )}
                      </div>

                      <p className="text-xs text-slate-500 dark:text-slate-400 mb-1">
                        💊 {med.salt_composition || '—'}
                      </p>
                      <p className="text-xs text-slate-500 dark:text-slate-400 mb-2">
                        🏭 {med.manufacturer || '—'}
                      </p>

                      <div className="flex items-center gap-2 flex-wrap mb-3">
                        {isInv ? (
                          <span className="badge-green">📦 Inventory</span>
                        ) : (
                          <>
                            <span className={scheduleColor(med.schedule_type)}>
                              {med.schedule_type}
                            </span>
                            <span className="badge-gray">{med.category}</span>
                          </>
                        )}
                      </div>

                      {/* Stock status */}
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
                        <span className="badge-gray pulse">Checking...</span>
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
                      {!isInv && (
                        <button
                          onClick={() => setExpanded(isOpen ? null : med.medicine_id)}
                          className="btn-secondary flex items-center gap-1 text-xs px-3 py-1.5"
                        >
                          Uses
                          {isOpen
                            ? <ChevronUp className="w-3 h-3" />
                            : <ChevronDown className="w-3 h-3" />}
                        </button>
                      )}
                    </div>
                  </div>

                  {/* Uses expander */}
                  {isOpen && !isInv && (
                    <div className="mt-3 pt-3 border-t border-slate-200 dark:border-slate-800
                                    text-xs text-slate-600 dark:text-slate-400 leading-relaxed fade-in">
                      <span className="text-slate-800 dark:text-slate-200 font-medium">Uses: </span>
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
