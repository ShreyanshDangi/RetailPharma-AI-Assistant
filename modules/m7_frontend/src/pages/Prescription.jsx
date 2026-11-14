import { useState, useRef, useEffect } from 'react'
import { FileText, Upload, CheckCircle, XCircle, Clock } from 'lucide-react'
import {
  uploadPrescription, startOrder, getPrescriptions,
  getAgentStatus, postSimulatorReply,
  getWholesalersByMed, searchMedicines, formatINR, BASE, getPdfUrl
} from '../api'
import toast from 'react-hot-toast'

// ── Confirm order helper ──────────────────────────────────────
async function confirmOrderById(winnerReqId) {
  const r = await fetch(
    `${BASE}/api/orders/confirm/${winnerReqId}`,
    { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' }
  )
  return r.json()
}

// ── Mini reply form ───────────────────────────────────────────
function ReplyForm({ session, medicineName, quantity, contacted, onClose }) {
  const [selW,      setSelW]      = useState(contacted[0] || null)
  const [available, setAvailable] = useState(true)
  const [price,     setPrice]     = useState(85)
  const [reqId,     setReqId]     = useState(0)
  const [sending,   setSending]   = useState(false)

  useEffect(() => {
    const fetchId = async () => {
      try {
        const r = await fetch(
          `${BASE}/api/simulator/order-request-id?session_id=${session}`
        )
        if (r.ok) {
          const d = await r.json()
          setReqId(d.order_request_id || 0)
        }
      } catch {}
    }
    fetchId()
    const t = setInterval(fetchId, 3000)
    return () => clearInterval(t)
  }, [session])

  const handleSend = async () => {
    if (!selW || reqId === 0) { toast.error('Still loading, try again in a moment'); return }
    setSending(true)
    try {
      await postSimulatorReply({
        wholesaler_id:    selW.id,
        order_request_id: reqId,
        medicine_name:    medicineName,
        available,
        quantity,
        price,
        message: available
          ? `haan bhai, ${medicineName} available hai. ${quantity} strip, ${Math.round(price)} rupaye.`
          : `nahi bhai, ${medicineName} abhi nahi hai.`,
      })
      toast.success(`✅ Reply sent for ${medicineName}!`)
      onClose()
    } catch {
      toast.error('Failed to send reply')
    } finally { setSending(false) }
  }

  return (
    <div className="space-y-2 mt-2 p-2 bg-white dark:bg-slate-800 rounded-lg border border-slate-200 dark:border-slate-700">
      {contacted.length > 0 && (
        <div>
          <label className="label">Replying as wholesaler</label>
          <select className="input text-xs py-1"
            value={selW?.id || ''}
            onChange={e => setSelW(contacted.find(w => w.id === +e.target.value))}>
            {contacted.map(w => (
              <option key={w.id} value={w.id}>{w.name}</option>
            ))}
          </select>
          {selW && (
            <p className="text-slate-500 dark:text-slate-400 text-xs mt-1">
              📍 {selW.address} · 📱 {selW.whatsapp_number}
            </p>
          )}
        </div>
      )}
      <div className="flex gap-2">
        <button onClick={() => setAvailable(true)}
          className={`flex-1 py-1 rounded text-xs font-medium border transition-all
            ${available ? 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 border-emerald-500/30'
                        : 'bg-slate-100 dark:bg-slate-800 text-slate-500 dark:text-slate-400 border-slate-200 dark:border-slate-700'}`}>
          Yes ✅
        </button>
        <button onClick={() => setAvailable(false)}
          className={`flex-1 py-1 rounded text-xs font-medium border transition-all
            ${!available ? 'bg-red-500/15 text-red-600 dark:text-red-400 border-red-500/30'
                         : 'bg-slate-100 dark:bg-slate-800 text-slate-500 dark:text-slate-400 border-slate-200 dark:border-slate-700'}`}>
          No ❌
        </button>
      </div>
      {available && (
        <div>
          <label className="label">Price per unit (₹)</label>
          <input className="input text-xs py-1" type="number"
            value={price} onChange={e => setPrice(+e.target.value)} />
        </div>
      )}
      <div className="flex gap-2">
        <button onClick={handleSend} disabled={sending || reqId === 0}
          className="btn-primary text-xs py-1 px-3">
          {sending ? 'Sending...' : reqId === 0 ? 'Loading...' : '📤 Send Reply'}
        </button>
        <button onClick={onClose} className="btn-secondary text-xs py-1 px-3">Cancel</button>
      </div>
    </div>
  )
}

// ── Single agent status tracker ───────────────────────────────
function SingleAgentStatus({ session, medicineName, quantity }) {
  const [status,    setStatus]    = useState(null)
  const [contacted, setContacted] = useState([])
  const [showForm,  setShowForm]  = useState(false)
  const [confirmed, setConfirmed] = useState(null)
  const pollRef = useRef(null)

  useEffect(() => {
    if (!session) return
    const poll = async () => {
      try {
        const r = await getAgentStatus(session)
        const d = r.data
        setStatus(d)
        if (d.manufacturer && contacted.length === 0) {
          try {
            const wr = await getWholesalersByMed(medicineName)
            setContacted(wr.data.wholesalers || [])
          } catch {}
        }
        const s = d.status
        if (['order_ready','in_stock','no_wholesalers','timed_out','error'].includes(s)) {
          clearInterval(pollRef.current)
        }
      } catch {}
    }
    poll()
    pollRef.current = setInterval(poll, 5000)
    return () => clearInterval(pollRef.current)
  }, [session])

  const handleConfirm = async () => {
    const winnerReq = status?.winner_order_request_id
    if (!winnerReq) return
    try {
      const d = await confirmOrderById(winnerReq)
      setConfirmed(d)
      toast.success(`✅ Order confirmed for ${medicineName}!`)
    } catch { toast.error('Failed to confirm') }
  }

  const s        = status?.status || 'starting'
  const isWait   = s === 'requests_sent' && (status?.wholesalers_contacted || 0) > 0
  const isRun    = ['pending','requests_sent','reply_received'].includes(s)
  const polls    = status?.poll_attempts || 0
  const mfr      = status?.manufacturer || ''

  return (
    <div className="mt-1 p-2 bg-slate-50 dark:bg-slate-800/80 rounded-lg border border-slate-200 dark:border-slate-700 text-xs">
      <p className="text-slate-500 dark:text-slate-400 mb-1">
        🏭 <span className="text-slate-700 dark:text-slate-300">{mfr || '...'}</span>
        {contacted.length > 0 && (
          <span> · <span className="text-indigo-500 dark:text-indigo-400">{contacted.map(w=>w.name).join(', ')}</span></span>
        )}
      </p>

      {confirmed ? (
        <div>
          <p className="text-emerald-500 dark:text-emerald-400 font-medium">✅ Order #{confirmed.order_id} confirmed!</p>
          <a href={`${BASE}/api/orders/download-pdf/${confirmed.order_id}`}
             target="_blank" rel="noreferrer" className="text-indigo-500 dark:text-indigo-400 hover:underline">
            📄 Download PDF
          </a>
        </div>
      ) : s === 'order_ready' ? (
        <div className="space-y-1">
          <p className="text-emerald-500 dark:text-emerald-400">
            🎯 {status?.winner_wholesaler_name} — {formatINR(status?.winner_price)}/unit
          </p>
          <button onClick={handleConfirm} className="btn-primary text-xs py-1 px-3">
            ✅ Confirm Order
          </button>
        </div>
      ) : s === 'no_wholesalers' ? (
        <p className="text-red-500 dark:text-red-400">❌ No wholesalers found for {mfr}</p>
      ) : s === 'in_stock' ? (
        <p className="text-emerald-500 dark:text-emerald-400">✅ Already in stock</p>
      ) : s === 'timed_out' ? (
        <p className="text-amber-500 dark:text-amber-400">⏰ No reply in 10 minutes</p>
      ) : isRun ? (
        <div>
          <p className="text-slate-500 dark:text-slate-400 pulse mb-1">
            {s === 'pending'        && '🔍 Checking stock...'}
            {s === 'requests_sent'  && `📤 Waiting reply from ${contacted.map(w=>w.name).join(', ') || 'wholesaler'}... (Poll #${polls})`}
            {s === 'reply_received' && '📩 Parsing reply...'}
          </p>
          {isWait && !showForm && (
            <button onClick={() => setShowForm(true)}
              className="btn-secondary text-xs py-1 px-3">
              📱 Reply as {contacted[0]?.name || 'Wholesaler'}
            </button>
          )}
          {isWait && showForm && (
            <ReplyForm
              session={session}
              medicineName={medicineName}
              quantity={quantity}
              contacted={contacted}
              onClose={() => setShowForm(false)}
            />
          )}
        </div>
      ) : (
        <p className="text-slate-500 dark:text-slate-400 pulse">Starting...</p>
      )}
    </div>
  )
}

// ── Similar medicines with their own agent trackers ───────────
function SimilarMedicines({ medicineName, allSessions, onOrder }) {
  const [similar, setSimilar] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const fetch = async () => {
      try {
        const r = await searchMedicines(medicineName, 8)
        const results = (r.data.results || [])
          .filter(m => m.brand_name.toLowerCase() !== medicineName.toLowerCase())
          .slice(0, 5)
        setSimilar(results)
      } catch {}
      finally { setLoading(false) }
    }
    fetch()
  }, [medicineName])

  if (loading) return (
    <div className="mt-2 p-2 rounded-lg bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700">
      <p className="text-xs text-slate-500 dark:text-slate-400 pulse">🔍 Finding similar medicines...</p>
    </div>
  )

  return (
    <div className="mt-2 p-2 rounded-lg bg-amber-500/10 border border-amber-500/20">
      <p className="text-xs font-medium text-amber-500 dark:text-amber-400 mb-2">
        🔄 No wholesaler found. Order a similar medicine instead:
      </p>
      {similar.length === 0 ? (
        <p className="text-xs text-slate-500 dark:text-slate-400">No similar medicines found.</p>
      ) : (
        <div className="space-y-2">
          {similar.map((med, i) => {
            const sid = allSessions[med.brand_name]
            return (
              <div key={i} className="p-2 rounded bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700">
                <div className="flex items-center justify-between mb-1">
                  <div className="flex-1 min-w-0 mr-2">
                    <p className="text-xs font-medium text-slate-800 dark:text-slate-100 truncate">{med.brand_name}</p>
                    <p className="text-xs text-slate-500 dark:text-slate-400 truncate">🏭 {med.manufacturer}</p>
                    <p className="text-xs text-slate-600 dark:text-slate-300 truncate">
                      💊 {med.salt_composition?.slice(0, 40)}
                    </p>
                  </div>
                  {!sid ? (
                    <button
                      onClick={() => onOrder(med.brand_name)}
                      className="btn-primary text-xs py-1 px-3 shrink-0"
                    >
                      Order
                    </button>
                  ) : (
                    <span className="badge-blue shrink-0 flex items-center gap-1">
                      <Clock className="w-3 h-3" /> Ordering
                    </span>
                  )}
                </div>
                {/* Show agent tracker for this alternative medicine */}
                {sid && (
                  <SingleAgentStatus
                    session={sid}
                    medicineName={med.brand_name}
                    quantity={5}
                  />
                )}
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}

// ── Main agent tracker ────────────────────────────────────────
function AgentTracker({ session, medicineName, quantity, allSessions, onOrderSimilar }) {
  const [status,    setStatus]    = useState(null)
  const [contacted, setContacted] = useState([])
  const [showForm,  setShowForm]  = useState(false)
  const [confirmed, setConfirmed] = useState(null)
  const pollRef = useRef(null)

  useEffect(() => {
    if (!session) return
    const poll = async () => {
      try {
        const r = await getAgentStatus(session)
        const d = r.data
        setStatus(d)
        if (d.manufacturer && contacted.length === 0) {
          try {
            const wr = await getWholesalersByMed(medicineName)
            setContacted(wr.data.wholesalers || [])
          } catch {}
        }
        const s = d.status
        if (['order_ready','in_stock','no_wholesalers','timed_out','error'].includes(s)) {
          clearInterval(pollRef.current)
        }
      } catch {}
    }
    poll()
    pollRef.current = setInterval(poll, 5000)
    return () => clearInterval(pollRef.current)
  }, [session])

  const handleConfirm = async () => {
    const winnerReq = status?.winner_order_request_id
    if (!winnerReq) return
    try {
      const d = await confirmOrderById(winnerReq)
      setConfirmed(d)
      toast.success(`✅ Order confirmed for ${medicineName}!`)
    } catch { toast.error('Failed to confirm') }
  }

  const s      = status?.status || 'starting'
  const isWait = s === 'requests_sent' && (status?.wholesalers_contacted || 0) > 0
  const isRun  = ['pending','requests_sent','reply_received'].includes(s)
  const polls  = status?.poll_attempts || 0
  const mfr    = status?.manufacturer || ''

  return (
    <div className="mt-2 p-3 bg-slate-50 dark:bg-slate-800/60 rounded-lg border border-slate-200 dark:border-slate-700 text-xs">
      {mfr && (
        <p className="text-slate-500 dark:text-slate-400 mb-2">
          🏭 <span className="text-slate-700 dark:text-slate-300 font-medium">{mfr}</span>
          {contacted.length > 0 && (
            <span> · Contacted:{' '}
              <span className="text-indigo-500 dark:text-indigo-400 font-medium">
                {contacted.map(w => w.name).join(', ')}
              </span>
            </span>
          )}
        </p>
      )}

      {confirmed ? (
        <div className="space-y-1">
          <p className="text-emerald-500 dark:text-emerald-400 font-medium">✅ Order #{confirmed.order_id} confirmed!</p>
          <a href={`${BASE}/api/orders/download-pdf/${confirmed.order_id}`}
             target="_blank" rel="noreferrer" className="text-indigo-500 dark:text-indigo-400 hover:underline">
            📄 Download PDF
          </a>
        </div>
      ) : s === 'order_ready' ? (
        <div className="space-y-2">
          <p className="text-emerald-500 dark:text-emerald-400 font-semibold">
            🎯 {status?.winner_wholesaler_name} — {formatINR(status?.winner_price)}/unit
          </p>
          <button onClick={handleConfirm} className="btn-primary text-xs py-1 px-3">
            ✅ Confirm Order
          </button>
        </div>
      ) : s === 'no_wholesalers' ? (
        <div>
          <p className="text-red-500 dark:text-red-400 mb-1">❌ No wholesalers found for <strong>{mfr}</strong></p>
          <SimilarMedicines
            medicineName={medicineName}
            allSessions={allSessions}
            onOrder={onOrderSimilar}
          />
        </div>
      ) : s === 'in_stock' ? (
        <p className="text-emerald-500 dark:text-emerald-400">✅ Already in stock</p>
      ) : s === 'timed_out' ? (
        <div>
          <p className="text-amber-500 dark:text-amber-400 mb-1">⏰ No reply in 10 minutes</p>
          <SimilarMedicines
            medicineName={medicineName}
            allSessions={allSessions}
            onOrder={onOrderSimilar}
          />
        </div>
      ) : isRun ? (
        <div>
          <p className="text-slate-500 dark:text-slate-400 pulse mb-2">
            {s === 'pending'        && '🔍 Checking stock...'}
            {s === 'requests_sent'  && `📤 Waiting for reply from ${contacted.map(w=>w.name).join(', ') || 'wholesaler'}... (Poll #${polls})`}
            {s === 'reply_received' && '📩 Parsing reply...'}
          </p>
          {isWait && !showForm && (
            <button onClick={() => setShowForm(true)}
              className="btn-secondary text-xs py-1 px-3">
              📱 Reply as {contacted[0]?.name || 'Wholesaler'}
            </button>
          )}
          {isWait && showForm && (
            <ReplyForm
              session={session}
              medicineName={medicineName}
              quantity={quantity}
              contacted={contacted}
              onClose={() => setShowForm(false)}
            />
          )}
        </div>
      ) : (
        <p className="text-slate-500 dark:text-slate-400 pulse">Starting agent...</p>
      )}
    </div>
  )
}

// ── Main page ─────────────────────────────────────────────────
export default function Prescription() {
  const [file,       setFile]       = useState(null)
  const [preview,    setPreview]    = useState(null)
  const [customer,   setCustomer]   = useState('')
  const [processing, setProcessing] = useState(false)
  const [result,     setResult]     = useState(null)
  const [history,    setHistory]    = useState([])
  const [histLoaded, setHistLoaded] = useState(false)
  // sessions: { [medicineName]: sessionId } — tracks ALL agents including alternatives
  const [sessions,   setSessions]   = useState({})
  const fileRef = useRef()

  const handleFile = (f) => {
    if (!f) return
    setFile(f); setResult(null); setSessions({})
    const reader = new FileReader()
    reader.onload = e => setPreview(e.target.result)
    reader.readAsDataURL(f)
  }

  const handleDrop = (e) => {
    e.preventDefault()
    handleFile(e.dataTransfer.files[0])
  }

  const handleUpload = async () => {
    if (!file) { toast.error('Select an image first'); return }
    setProcessing(true); setResult(null); setSessions({})
    try {
      const fd = new FormData()
      fd.append('file', file)
      fd.append('customer_name', customer || 'Unknown')
      fd.append('auto_order', 'false')
      const r = await uploadPrescription(fd)
      setResult(r.data)
      toast.success(`Found ${r.data.total_medicines} medicines!`)
    } catch {
      toast.error('Processing failed. Check Tesseract is installed.')
    } finally { setProcessing(false) }
  }

  // Used for both original medicines AND alternatives
  const handleOrderOne = async (medName) => {
    if (sessions[medName]) return // already ordering
    try {
      const r = await startOrder({ medicine_name: medName, quantity: 5 })
      setSessions(s => ({ ...s, [medName]: r.data.session_id }))
      toast.success(`🤖 Agent started for ${medName}`)
    } catch { toast.error(`Failed to order ${medName}`) }
  }

  const handleOrderAll = async () => {
    const missing = (result?.medicines || []).filter(m => !m.in_stock)
    for (const med of missing) {
      await handleOrderOne(med.medicine_name)
      await new Promise(r => setTimeout(r, 500))
    }
  }

  const handleReset = () => {
    setFile(null); setPreview(null)
    setResult(null); setSessions({}); setCustomer('')
  }

  const loadHistory = async () => {
    if (histLoaded) return
    try {
      const r = await getPrescriptions()
      setHistory(r.data.prescriptions || [])
      setHistLoaded(true)
    } catch {}
  }

  const outOfStock  = (result?.medicines || []).filter(m => !m.in_stock)
  const anyOrdering = outOfStock.some(m => sessions[m.medicine_name])

  return (
    <div className="fade-in">
      <h1 className="text-2xl font-bold text-slate-800 dark:text-slate-100 mb-1">📋 Prescription Reader</h1>
      <p className="text-sm text-slate-500 dark:text-slate-400 mb-6">
        Upload a prescription — AI reads it and checks your stock automatically
      </p>

      {!result && (
        <div className="card mb-4">
          <div
            className={`border-2 border-dashed rounded-xl p-10 text-center cursor-pointer
                        transition-colors mb-4
                        ${file ? 'border-indigo-500/50 bg-indigo-500/5 dark:bg-indigo-500/10'
                               : 'border-slate-300 dark:border-slate-700 hover:border-slate-400 dark:hover:border-slate-500'}`}
            onDrop={handleDrop}
            onDragOver={e => e.preventDefault()}
            onClick={() => fileRef.current?.click()}
          >
            <input ref={fileRef} type="file" accept="image/*" className="hidden"
              onChange={e => handleFile(e.target.files[0])} />
            {preview ? (
              <img src={preview} alt="Prescription"
                className="max-h-48 mx-auto rounded-lg object-contain" />
            ) : (
              <>
                <Upload className="w-10 h-10 text-slate-400 dark:text-slate-500 mx-auto mb-3" />
                <p className="text-slate-600 dark:text-slate-300 text-sm font-medium mb-1">Click or drag to upload</p>
                <p className="text-xs text-slate-500 dark:text-slate-400">JPG, PNG supported</p>
              </>
            )}
          </div>
          {file && <p className="text-xs text-slate-500 dark:text-slate-400 mb-4 text-center">📎 {file.name}</p>}
          <div className="mb-4">
            <label className="label">Customer Name (optional)</label>
            <input className="input" placeholder="e.g. Rahul Sharma"
              value={customer} onChange={e => setCustomer(e.target.value)} />
          </div>
          <div className="flex gap-2">
            <button onClick={handleUpload} disabled={!file || processing}
              className="btn-primary flex items-center gap-2">
              {processing
                ? <><span className="pulse">⏳</span> Processing...</>
                : <><FileText className="w-4 h-4" /> Read Prescription</>}
            </button>
            {file && <button onClick={handleReset} className="btn-secondary">Clear</button>}
          </div>
        </div>
      )}

      {result && !processing && (
        <div className="fade-in">
          <div className="grid grid-cols-3 gap-3 mb-4">
            <div className="card text-center">
              <p className="text-2xl font-bold text-slate-800 dark:text-slate-100">{result.total_medicines}</p>
              <p className="text-xs text-slate-500 dark:text-slate-400">Found</p>
            </div>
            <div className="card text-center">
              <p className="text-2xl font-bold text-emerald-500 dark:text-emerald-400">{result.in_stock_count}</p>
              <p className="text-xs text-slate-500 dark:text-slate-400">In Stock</p>
            </div>
            <div className="card text-center">
              <p className="text-2xl font-bold text-red-500 dark:text-red-400">{result.out_of_stock_count}</p>
              <p className="text-xs text-slate-500 dark:text-slate-400">Need to Order</p>
            </div>
          </div>

          <div className="space-y-2 mb-4">
            {(result.medicines || []).map((med, i) => (
              <div key={i} className="card">
                <div className="flex items-center gap-4">
                  {med.in_stock
                    ? <CheckCircle className="w-5 h-5 text-emerald-500 dark:text-emerald-400 shrink-0" />
                    : <XCircle    className="w-5 h-5 text-red-500 dark:text-red-400 shrink-0" />
                  }
                  <div className="flex-1 min-w-0">
                    <p className="font-medium text-sm text-slate-800 dark:text-slate-100">{med.medicine_name}</p>
                    <p className="text-xs text-slate-500 dark:text-slate-400">
                      {[med.dosage, med.frequency, med.duration].filter(Boolean).join(' · ')}
                    </p>
                  </div>
                  {med.in_stock ? (
                    <span className="badge-green shrink-0">✅ {med.quantity_available} units</span>
                  ) : sessions[med.medicine_name] ? (
                    <span className="badge-blue shrink-0 flex items-center gap-1">
                      <Clock className="w-3 h-3" /> Ordering
                    </span>
                  ) : (
                    <button onClick={() => handleOrderOne(med.medicine_name)}
                      className="btn-primary text-xs px-3 py-1.5 shrink-0">
                      Order
                    </button>
                  )}
                </div>

                {sessions[med.medicine_name] && (
                  <AgentTracker
                    session={sessions[med.medicine_name]}
                    medicineName={med.medicine_name}
                    quantity={5}
                    allSessions={sessions}
                    onOrderSimilar={handleOrderOne}
                  />
                )}
              </div>
            ))}
          </div>

          {outOfStock.length > 0 && !anyOrdering && (
            <div className="flex gap-2 mb-4">
              <button onClick={handleOrderAll} className="btn-primary flex items-center gap-2">
                🚀 Order All Missing ({outOfStock.length})
              </button>
              <button onClick={handleReset} className="btn-secondary">Upload Another</button>
            </div>
          )}

          {anyOrdering && (
            <div className="p-3 rounded-lg bg-indigo-500/10 border border-indigo-500/20
                            text-indigo-600 dark:text-indigo-400 text-sm mb-4">
              🤖 Agents running. If no wholesaler is found, alternatives appear automatically.
              Go to <strong>Order History</strong> to see confirmed orders.
            </div>
          )}

          {outOfStock.length === 0 && (
            <button onClick={handleReset} className="btn-secondary">
              Upload Another Prescription
            </button>
          )}
        </div>
      )}

      <div className="mt-8">
        <button onClick={loadHistory}
          className="text-sm text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:hover:text-slate-200 mb-3 transition-colors">
          📚 View Prescription History
        </button>
        {histLoaded && history.length === 0 && (
          <p className="text-xs text-slate-500 dark:text-slate-400">No prescriptions yet.</p>
        )}
        {histLoaded && history.slice(0,10).map(rx => {
          const meds  = rx.extracted_medicines || []
          const inStk = meds.filter(m => m.in_stock).length
          const outSt = meds.filter(m => !m.in_stock).length
          return (
            <div key={rx.id} className="card mb-2 text-sm">
              <div className="flex items-center justify-between mb-2">
                <p className="font-medium text-slate-800 dark:text-slate-100">
                  {rx.customer_name} · {rx.created_at?.slice(0,16)}
                </p>
                <div className="flex gap-2">
                  <span className="badge-green">{inStk} in stock</span>
                  {outSt > 0 && <span className="badge-red">{outSt} needed</span>}
                </div>
              </div>
              <div className="flex flex-wrap gap-1">
                {meds.map((m,i) => (
                  <span key={i} className={m.in_stock ? 'badge-green' : 'badge-red'}>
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
