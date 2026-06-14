import { useState, useRef } from 'react'
import { FileText, Upload, CheckCircle, XCircle, ShoppingCart, Clock } from 'lucide-react'
import { uploadPrescription, startOrder, getPrescriptions } from '../api'
import toast from 'react-hot-toast'

export default function Prescription() {
  const [file,        setFile]        = useState(null)
  const [preview,     setPreview]     = useState(null)
  const [customer,    setCustomer]    = useState('')
  const [autoOrder,   setAutoOrder]   = useState(false)
  const [processing,  setProcessing]  = useState(false)
  const [result,      setResult]      = useState(null)
  const [history,     setHistory]     = useState([])
  const [histLoaded,  setHistLoaded]  = useState(false)
  const [ordering,    setOrdering]    = useState({})
  const fileRef = useRef()

  const handleFile = (f) => {
    if (!f) return
    setFile(f)
    setResult(null)
    const reader = new FileReader()
    reader.onload = (e) => setPreview(e.target.result)
    reader.readAsDataURL(f)
  }

  const handleDrop = (e) => {
    e.preventDefault()
    const f = e.dataTransfer.files[0]
    if (f) handleFile(f)
  }

  const handleUpload = async () => {
    if (!file) { toast.error('Please select a prescription image first'); return }
    setProcessing(true)
    setResult(null)
    try {
      const fd = new FormData()
      fd.append('file', file)
      fd.append('customer_name', customer || 'Unknown')
      fd.append('auto_order', autoOrder.toString())
      const r = await uploadPrescription(fd)
      setResult(r.data)
      toast.success(`Found ${r.data.total_medicines} medicines!`)
    } catch (err) {
      toast.error('Processing failed. Check that Tesseract is installed.')
    } finally {
      setProcessing(false)
    }
  }

  const handleOrderOne = async (medName) => {
    setOrdering(o => ({ ...o, [medName]: true }))
    try {
      const r = await startOrder({ medicine_name: medName, quantity: 5 })
      toast.success(`🤖 Ordering ${medName}... Session: ${r.data.session_id.slice(0,8)}`)
    } catch {
      toast.error(`Failed to order ${medName}`)
    } finally {
      setOrdering(o => ({ ...o, [medName]: false }))
    }
  }

  const handleOrderAll = async () => {
    const missing = (result?.medicines || []).filter(m => !m.in_stock)
    for (const med of missing) {
      await handleOrderOne(med.medicine_name)
    }
  }

  const loadHistory = async () => {
    if (histLoaded) return
    try {
      const r = await getPrescriptions()
      setHistory(r.data.prescriptions || [])
      setHistLoaded(true)
    } catch {}
  }

  const handleReset = () => {
    setFile(null)
    setPreview(null)
    setResult(null)
    setCustomer('')
  }

  const outOfStock = (result?.medicines || []).filter(m => !m.in_stock)

  return (
    <div className="fade-in">
      <h1 className="text-2xl font-bold text-white mb-1">📋 Prescription Reader</h1>
      <p className="text-sm text-slate-400 mb-6">
        Upload a prescription photo — AI reads it and checks your stock automatically
      </p>

      {/* Upload area */}
      {!result && (
        <div className="card mb-4">
          {/* Drop zone */}
          <div
            className={`border-2 border-dashed rounded-xl p-10 text-center cursor-pointer
                        transition-colors duration-150 mb-4
                        ${file
                          ? 'border-primary-500/50 bg-primary-500/5'
                          : 'border-surface-700 hover:border-surface-600'
                        }`}
            onDrop={handleDrop}
            onDragOver={e => e.preventDefault()}
            onClick={() => fileRef.current?.click()}
          >
            <input
              ref={fileRef}
              type="file"
              accept="image/*"
              className="hidden"
              onChange={e => handleFile(e.target.files[0])}
            />
            {preview ? (
              <img
                src={preview}
                alt="Prescription"
                className="max-h-48 mx-auto rounded-lg object-contain"
              />
            ) : (
              <>
                <Upload className="w-10 h-10 text-slate-500 mx-auto mb-3" />
                <p className="text-slate-400 text-sm font-medium mb-1">
                  Click or drag to upload prescription
                </p>
                <p className="text-xs text-slate-500">JPG, PNG supported</p>
              </>
            )}
          </div>

          {file && (
            <p className="text-xs text-slate-400 mb-4 text-center">
              📎 {file.name}
            </p>
          )}

          {/* Options */}
          <div className="grid grid-cols-2 gap-3 mb-4">
            <div>
              <label className="label">Customer Name (optional)</label>
              <input
                className="input"
                placeholder="e.g. Rahul Sharma"
                value={customer}
                onChange={e => setCustomer(e.target.value)}
              />
            </div>
            <div className="flex items-end pb-2">
              <label className="flex items-center gap-2 cursor-pointer">
                <div
                  onClick={() => setAutoOrder(v => !v)}
                  className={`w-10 h-5 rounded-full transition-colors duration-200 relative
                              ${autoOrder ? 'bg-primary-500' : 'bg-surface-700'}`}
                >
                  <div className={`absolute top-0.5 w-4 h-4 bg-white rounded-full
                                   shadow transition-transform duration-200
                                   ${autoOrder ? 'translate-x-5' : 'translate-x-0.5'}`} />
                </div>
                <span className="text-sm text-slate-300">Auto-order missing</span>
              </label>
            </div>
          </div>

          <div className="flex gap-2">
            <button
              onClick={handleUpload}
              disabled={!file || processing}
              className="btn-primary flex items-center gap-2"
            >
              {processing ? (
                <>
                  <span className="pulse">⏳</span> Processing...
                </>
              ) : (
                <>
                  <FileText className="w-4 h-4" /> Read Prescription
                </>
              )}
            </button>
            {file && (
              <button onClick={handleReset} className="btn-secondary">
                Clear
              </button>
            )}
          </div>
        </div>
      )}

      {/* Processing indicator */}
      {processing && (
        <div className="card text-center py-8 mb-4 fade-in">
          <div className="text-3xl mb-3 pulse">🔬</div>
          <p className="font-semibold text-white mb-1">Reading prescription...</p>
          <p className="text-sm text-slate-400">
            Running OCR + AI extraction + stock check
          </p>
        </div>
      )}

      {/* Results */}
      {result && !processing && (
        <div className="fade-in">
          {/* Summary */}
          <div className="grid grid-cols-3 gap-3 mb-4">
            <div className="card text-center">
              <p className="text-2xl font-bold text-white">{result.total_medicines}</p>
              <p className="text-xs text-slate-400">Medicines Found</p>
            </div>
            <div className="card text-center">
              <p className="text-2xl font-bold text-emerald-400">{result.in_stock_count}</p>
              <p className="text-xs text-slate-400">In Stock</p>
            </div>
            <div className="card text-center">
              <p className="text-2xl font-bold text-red-400">{result.out_of_stock_count}</p>
              <p className="text-xs text-slate-400">Need to Order</p>
            </div>
          </div>

          {/* Message */}
          <div className={`p-3 rounded-lg text-sm mb-4 border
            ${result.out_of_stock_count === 0
              ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20'
              : 'bg-amber-500/10 text-amber-400 border-amber-500/20'
            }`}>
            {result.message}
          </div>

          {/* Medicine list */}
          <div className="space-y-2 mb-4">
            {(result.medicines || []).map((med, i) => (
              <div key={i} className="card flex items-center gap-4">
                {med.in_stock
                  ? <CheckCircle className="w-5 h-5 text-emerald-400 shrink-0" />
                  : <XCircle    className="w-5 h-5 text-red-400 shrink-0" />
                }
                <div className="flex-1 min-w-0">
                  <p className="font-medium text-sm text-white">{med.medicine_name}</p>
                  <p className="text-xs text-slate-400">
                    {[med.dosage, med.frequency, med.duration]
                      .filter(Boolean).join(' · ')}
                  </p>
                </div>
                {med.in_stock ? (
                  <span className="badge-green shrink-0">
                    ✅ {med.quantity_available} units
                  </span>
                ) : med.order_session_id ? (
                  <span className="badge-blue shrink-0 flex items-center gap-1">
                    <Clock className="w-3 h-3" /> Ordering...
                  </span>
                ) : (
                  <button
                    onClick={() => handleOrderOne(med.medicine_name)}
                    disabled={ordering[med.medicine_name]}
                    className="btn-primary text-xs px-3 py-1.5 flex items-center gap-1 shrink-0"
                  >
                    <ShoppingCart className="w-3 h-3" />
                    {ordering[med.medicine_name] ? 'Starting...' : 'Order'}
                  </button>
                )}
              </div>
            ))}
          </div>

          {/* Order all missing */}
          {outOfStock.length > 0 && !result.auto_order_started && (
            <div className="flex gap-2">
              <button onClick={handleOrderAll} className="btn-primary flex items-center gap-2">
                <ShoppingCart className="w-4 h-4" />
                Order All Missing ({outOfStock.length})
              </button>
              <button onClick={handleReset} className="btn-secondary">
                Upload Another
              </button>
            </div>
          )}

          {result.auto_order_started && (
            <div className="p-3 rounded-lg bg-primary-500/10 border border-primary-500/20
                            text-primary-400 text-sm mb-3">
              🤖 Auto-ordering started for {result.order_session_ids?.length} medicines.
              Go to <strong>Order Medicine</strong> page to monitor.
            </div>
          )}

          {outOfStock.length === 0 && (
            <button onClick={handleReset} className="btn-secondary">
              Upload Another Prescription
            </button>
          )}
        </div>
      )}

      {/* History */}
      <div className="mt-8">
        <button
          onClick={loadHistory}
          className="text-sm text-slate-400 hover:text-slate-200 
                     flex items-center gap-1 mb-3 transition-colors"
        >
          📚 View Prescription History
        </button>
        {histLoaded && history.length === 0 && (
          <p className="text-xs text-slate-500">No prescriptions yet.</p>
        )}
        {histLoaded && history.slice(0, 10).map(rx => {
          const meds    = rx.extracted_medicines || []
          const inStk   = meds.filter(m => m.in_stock).length
          const outStk  = meds.filter(m => !m.in_stock).length
          return (
            <div key={rx.id} className="card mb-2 text-sm">
              <div className="flex items-center justify-between mb-2">
                <p className="font-medium text-white">
                  {rx.customer_name} · {rx.created_at?.slice(0,16)}
                </p>
                <div className="flex gap-2">
                  <span className="badge-green">{inStk} in stock</span>
                  {outStk > 0 && <span className="badge-red">{outStk} needed</span>}
                </div>
              </div>
              <div className="flex flex-wrap gap-1">
                {meds.map((m, i) => (
                  <span key={i}
                    className={m.in_stock ? 'badge-green' : 'badge-red'}>
                    {m.in_stock ? '✅' : '❌'} {m.medicine_name}
                  </span>
                ))}
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
