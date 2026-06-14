import { useState, useRef, useEffect } from 'react'
import { FileText, Upload, CheckCircle, XCircle, Clock, Search } from 'lucide-react'
import {
  uploadPrescription, startOrder, getPrescriptions,
  getAgentStatus, postSimulatorReply,
  getWholesalersByMed, searchMedicines, formatINR
} from '../api'
import toast from 'react-hot-toast'

// ── Similar medicines — shown only when no wholesaler found ───
function SimilarMedicines({ medicineName, onOrder }) {
  const [similar,  setSimilar]  = useState([])
  const [loading,  setLoading]  = useState(false)
  const [searched, setSearched] = useState(false)

  const handleSearch = async () => {
    setLoading(true)
    try {
      const r = await searchMedicines(medicineName, 6)
      const results = (r.data.results || []).filter(
        m => m.brand_name.toLowerCase() !== medicineName.toLowerCase()
      )
      setSimilar(results)
      setSearched(true)
    } catch {
      toast.error('Could not search similar medicines')
    } finally { setLoading(false) }
  }

  // Auto-search when component mounts
  useEffect(() => { handleSearch() }, [])

  if (loading) return (
    <div className="mt-2 p-2 bg-slate-800/50 rounded-lg border border-slate-700">
      <p className="text-xs text-slate-400 pulse">🔍 Finding similar medicines...</p>
    </div>
  )

  if (searched && similar.length === 0) return (
    <div className="mt-2 p-2 bg-slate-800/50 rounded-lg border border-slate-700">
      <p className="text-xs text-slate-500">No similar medicines found in database.</p>
    </div>
  )

  if (!searched) return null

  return (
    <div className="mt-2 p-2 bg-slate-800/50 rounded-lg border border-amber-500/20">
      <p className="text-xs text-amber-400 font-medium mb-2">
        🔄 No wholesaler found. Try ordering a similar medicine instead:
      </p>
      <div className="space-y-1">
        {similar.slice(0, 4).map((med, i) => (
          <div key={i}
            className="flex items-center justify-between py-1.5 px-2
                       rounded bg-slate-900 border border-slate-700">
            <div className="flex-1 min-w-0">
              <p className="text-xs font-medium text-white">{med.brand_name}</p>
              <p className="text-xs text-slate-500">
                {med.manufacturer} · {med.salt_composition?.slice(0, 35)}
              </p>
            </div>
            <button
              onClick={() => onOrder(med.brand_name)}
              className="btn-primary text-xs py-1 px-2 ml-2 shrink-0"
            >
              Order This
            </button>
          </div>
        ))}
      </div>
    </div>
  )
}

// ── Mini agent tracker ────────────────────────────────────────
function AgentTracker({ session, medicineName, quantity, onNoWholesaler, onOrderSimilar }) {
  const [status,    setStatus]    = useState(null)
  const [selW,      setSelW]      = useState(null)
  const [available, setAvailable] = useState(true)
  const [price,     setPrice]     = useState(85)
  const [reqId,     setReqId]     = useState(0)
  const [sending,   setSending]   = useState(false)
  const [confirmed, setConfirmed] = useState(null)
  const [showForm,  setShowForm]  = useState(false)
  const [contacted, setContacted] = useState([])
  const pollRef = useRef(null)

  useEffect(() => {
    if (!session) return
    const poll = async () => {
      try {
        const r = await getAgentStatus(session)
        const d = r.data
        setStatus(d)

        // Fetch contacted wholesalers once we know the manufacturer
        if (d.manufacturer && contacted.length === 0) {
          try {
            const wr = await getWholesalersByMed(medicineName)
            const list = wr.data.wholesalers || []
            setContacted(list)
            if (list.length > 0) setSelW(list[0])
          } catch {}
        }

        const s = d.status
        if (['order_ready','in_stock','no_wholesalers','timed_out','error'].includes(s)) {
          clearInterval(pollRef.current)
          // Notify parent when no wholesaler found
          if (s === 'no_wholesalers') onNoWholesaler?.()
        }
      } catch {}
    }
    poll()
    pollRef.current = setInterval(poll, 5000)
    return () => clearInterval(pollRef.current)
  }, [session])

  // Fetch order_request_id when waiting
  useEffect(() => {
    if (status?.status === 'requests_sent' && reqId === 0) {
      const fetchId = async () => {
        try {
          const r = await fetch(
            `http://localhost:8000/api/simulator/order-request-id?session_id=${session}`
          )
          if (r.ok) {
            const d = await r.json()
            setReqId(d.order_request_id || 0)
          }
        } catch {}
      }
      fetchId()
    }
  }, [status?.status, session, reqId])

  const handleSend = async () => {
    if (!selW || reqId === 0) { toast.error('Still loading...'); return }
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
      setShowForm(false)
    } catch {
      toast.error('Failed to send reply')
    } finally { setSending(false) }
  }

  const handleConfirm = async () => {
    const winnerReq = status?.winner_order_request_id
    if (!winnerReq) return
    try {
      const r = await fetch(
        `http://localhost:8000/api/orders/confirm/${winnerReq}`,
        { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' }
      )
      const d = await r.json()
      setConfirmed(d)
      toast.success(`✅ Order confirmed for ${medicineName}!`)
    } catch { toast.error('Failed to confirm') }
  }

  const agentStatus = status?.status || 'starting'
  const isWaiting   = agentStatus === 'requests_sent' && (status?.wholesalers_contacted || 0) > 0
  const isRunning   = ['pending','requests_sent','reply_received'].includes(agentStatus)
  const polls       = status?.poll_attempts || 0
  const mfr         = status?.manufacturer || ''

  return (
    <div className="mt-2 p-3 bg-slate-800/50 rounded-lg border border-slate-700 text-xs">

      {/* Manufacturer + wholesaler contacted */}
      {mfr && (
        <p className="text-slate-500 mb-1">
          🏭 <span className="text-slate-400">{mfr}</span>
          {contacted.length > 0 && (
            <span> · Contacted:{' '}
              <span className="text-indigo-400 font-medium">
                {contacted.map(w => w.name).join(', ')}
              </span>
            </span>
          )}
        </p>
      )}

      {confirmed ? (
        <div className="space-y-1">
          <p className="text-emerald-400 font-medium">✅ Order #{confirmed.order_id} confirmed!</p>
          <a href={`http://localhost:8000/api/orders/download-pdf/${confirmed.order_id}`}
             target="_blank" rel="noreferrer"
             className="text-indigo-400 hover:underline">📄 Download PDF</a>
        </div>

      ) : agentStatus === 'order_ready' ? (
        <div className="space-y-2">
          <p className="text-emerald-400">
            🎯 {status?.winner_wholesaler_name} — {formatINR(status?.winner_price)}/unit
          </p>
          <button onClick={handleConfirm} className="btn-primary text-xs py-1 px-3">
            ✅ Confirm Order
          </button>
        </div>

      ) : agentStatus === 'no_wholesalers' ? (
        <div>
          <p className="text-red-400 mb-2">
            ❌ No wholesalers found for <strong>{mfr}</strong>
          </p>
          {/* Similar medicines shown HERE — after failure */}
          <SimilarMedicines
            medicineName={medicineName}
            onOrder={onOrderSimilar}
          />
        </div>

      ) : agentStatus === 'in_stock' ? (
        <p className="text-emerald-400">✅ Already in stock</p>

      ) : agentStatus === 'timed_out' ? (
        <div>
          <p className="text-amber-400 mb-2">⏰ No reply in 10 minutes</p>
          <SimilarMedicines
            medicineName={medicineName}
            onOrder={onOrderSimilar}
          />
        </div>

      ) : isRunning ? (
        <div>
          <p className="text-slate-400 pulse mb-2">
            {agentStatus === 'pending'        && '🔍 Checking stock...'}
            {agentStatus === 'requests_sent'  && `📤 Waiting for reply from ${contacted.map(w=>w.name).join(', ') || 'wholesaler'}... (Poll #${polls})`}
            {agentStatus === 'reply_received' && '📩 Parsing reply...'}
          </p>

          {isWaiting && !showForm && (
            <button onClick={() => setShowForm(true)}
              className="btn-secondary text-xs py-1 px-3">
              📱 Reply as {contacted[0]?.name || 'Wholesaler'}
            </button>
          )}

          {isWaiting && showForm && (
            <div className="space-y-2 mt-2 p-2 bg-slate-900 rounded-lg border border-slate-700">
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
                  <p className="text-slate-500 mt-1">
                    📍 {selW.address} · 📱 {selW.whatsapp_number}
                  </p>
                )}
              </div>
              <div className="flex gap-2">
                <button onClick={() => setAvailable(true)}
                  className={`flex-1 py-1 rounded text-xs font-medium border transition-all
                    ${available ? 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30'
                                : 'bg-slate-800 text-slate-400 border-slate-700'}`}>
                  Yes ✅
                </button>
                <button onClick={() => setAvailable(false)}
                  className={`flex-1 py-1 rounded text-xs font-medium border transition-all
                    ${!available ? 'bg-red-500/15 text-red-400 border-red-500/30'
                                 : 'bg-slate-800 text-slate-400 border-slate-700'}`}>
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
                <button onClick={() => setShowForm(false)}
                  className="btn-secondary text-xs py-1 px-3">Cancel</button>
              </div>
            </div>
          )}
        </div>
      ) : (
        <p className="text-slate-500 pulse">Starting agent...</p>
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
    if (!file) { toast.error('Select a prescription image first'); return }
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
      toast.error('Processing failed. Check that Tesseract is installed.')
    } finally { setProcessing(false) }
  }

  const handleOrderOne = async (medName) => {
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
      <h1 className="text-2xl font-bold text-white mb-1">📋 Prescription Reader</h1>
      <p className="text-sm text-slate-400 mb-6">
        Upload a prescription — AI reads it and checks your stock automatically
      </p>

      {!result && (
        <div className="card mb-4">
          <div
            className={`border-2 border-dashed rounded-xl p-10 text-center cursor-pointer
                        transition-colors duration-150 mb-4
                        ${file ? 'border-indigo-500/50 bg-indigo-500/5'
                               : 'border-slate-700 hover:border-slate-600'}`}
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
                <Upload className="w-10 h-10 text-slate-500 mx-auto mb-3" />
                <p className="text-slate-400 text-sm font-medium mb-1">
                  Click or drag to upload
                </p>
                <p className="text-xs text-slate-500">JPG, PNG supported</p>
              </>
            )}
          </div>

          {file && <p className="text-xs text-slate-400 mb-4 text-center">📎 {file.name}</p>}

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
            {file && (
              <button onClick={handleReset} className="btn-secondary">Clear</button>
            )}
          </div>
        </div>
      )}

      {result && !processing && (
        <div className="fade-in">
          <div className="grid grid-cols-3 gap-3 mb-4">
            <div className="card text-center">
              <p className="text-2xl font-bold text-white">{result.total_medicines}</p>
              <p className="text-xs text-slate-400">Found</p>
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

          <div className="space-y-2 mb-4">
            {(result.medicines || []).map((med, i) => (
              <div key={i} className="card">
                <div className="flex items-center gap-4">
                  {med.in_stock
                    ? <CheckCircle className="w-5 h-5 text-emerald-400 shrink-0" />
                    : <XCircle    className="w-5 h-5 text-red-400 shrink-0" />
                  }
                  <div className="flex-1 min-w-0">
                    <p className="font-medium text-sm text-white">{med.medicine_name}</p>
                    <p className="text-xs text-slate-400">
                      {[med.dosage, med.frequency, med.duration].filter(Boolean).join(' · ')}
                    </p>
                  </div>
                  {med.in_stock ? (
                    <span className="badge-green shrink-0">
                      ✅ {med.quantity_available} units
                    </span>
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

                {/* Agent tracker — similar medicines shown ONLY on no_wholesalers/timed_out */}
                {sessions[med.medicine_name] && (
                  <AgentTracker
                    session={sessions[med.medicine_name]}
                    medicineName={med.medicine_name}
                    quantity={5}
                    onOrderSimilar={handleOrderOne}
                  />
                )}
              </div>
            ))}
          </div>

          {/* Order All Missing — only before any ordering starts */}
          {outOfStock.length > 0 && !anyOrdering && (
            <div className="flex gap-2 mb-4">
              <button onClick={handleOrderAll}
                className="btn-primary flex items-center gap-2">
                🚀 Order All Missing ({outOfStock.length})
              </button>
              <button onClick={handleReset} className="btn-secondary">
                Upload Another
              </button>
            </div>
          )}

          {anyOrdering && (
            <div className="p-3 rounded-lg bg-indigo-500/10 border border-indigo-500/20
                            text-indigo-400 text-sm mb-4">
              🤖 Agents running. Reply to each wholesaler using the panels above.
              If no wholesaler is found, similar medicines will appear automatically.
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
          className="text-sm text-slate-400 hover:text-slate-200 mb-3 transition-colors">
          📚 View Prescription History
        </button>
        {histLoaded && history.length === 0 && (
          <p className="text-xs text-slate-500">No prescriptions yet.</p>
        )}
        {histLoaded && history.slice(0, 10).map(rx => {
          const meds  = rx.extracted_medicines || []
          const inStk = meds.filter(m => m.in_stock).length
          const outSt = meds.filter(m => !m.in_stock).length
          return (
            <div key={rx.id} className="card mb-2 text-sm">
              <div className="flex items-center justify-between mb-2">
                <p className="font-medium text-white">
                  {rx.customer_name} · {rx.created_at?.slice(0,16)}
                </p>
                <div className="flex gap-2">
                  <span className="badge-green">{inStk} in stock</span>
                  {outSt > 0 && <span className="badge-red">{outSt} needed</span>}
                </div>
              </div>
              <div className="flex flex-wrap gap-1">
                {meds.map((m, i) => (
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
