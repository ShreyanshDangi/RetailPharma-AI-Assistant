import { useState, useRef, useEffect } from 'react'
import { FileText, Upload, CheckCircle, XCircle, Clock } from 'lucide-react'
import { uploadPrescription, startOrder, getPrescriptions,
         getAgentStatus, getWholesalers, postSimulatorReply, formatINR } from '../api'
import toast from 'react-hot-toast'

// ── Mini agent tracker for one medicine ──────────────────────
function AgentTracker({ session, medicineName, quantity }) {
  const [status,      setStatus]      = useState(null)
  const [showReply,   setShowReply]   = useState(false)
  const [wholesalers, setWholesalers] = useState([])
  const [selW,        setSelW]        = useState(null)
  const [available,   setAvailable]   = useState(true)
  const [price,       setPrice]       = useState(85)
  const [reqId,       setReqId]       = useState(0)
  const [sending,     setSending]     = useState(false)
  const [confirmed,   setConfirmed]   = useState(null)
  const pollRef = useRef(null)

  useEffect(() => {
    getWholesalers().then(r => {
      const list = r.data.wholesalers || []
      setWholesalers(list)
      if (list.length > 0) setSelW(list[0])
    }).catch(() => {})
  }, [])

  useEffect(() => {
    if (!session) return
    const poll = async () => {
      try {
        const r = await getAgentStatus(session)
        setStatus(r.data)
        const s = r.data.status
        if (['order_ready','in_stock','no_wholesalers','timed_out','error'].includes(s)) {
          clearInterval(pollRef.current)
        }
      } catch {}
    }
    poll()
    pollRef.current = setInterval(poll, 5000)
    return () => clearInterval(pollRef.current)
  }, [session])

  // Fetch order_request_id when requests are sent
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
    if (!selW || reqId === 0) {
      toast.error('Still loading... wait a moment')
      return
    }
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
          ? `haan bhai, ${medicineName} available hai. ${quantity} strip, ${Math.round(price)} rupaye per strip.`
          : `nahi bhai, ${medicineName} stock mein nahi hai.`,
      })
      toast.success(`✅ Reply sent for ${medicineName}!`)
      setShowReply(false)
    } catch {
      toast.error('Failed to send reply')
    } finally {
      setSending(false)
    }
  }

  const handleConfirm = async () => {
    const winnerReq = status?.winner_order_request_id
    if (!winnerReq) return
    try {
      const r = await fetch(`http://localhost:8000/api/orders/confirm/${winnerReq}`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}'
      })
      const d = await r.json()
      setConfirmed(d)
      toast.success(`✅ Order confirmed for ${medicineName}!`)
    } catch {
      toast.error('Failed to confirm order')
    }
  }

  const agentStatus = status?.status || 'starting'
  const reqSent     = status?.wholesalers_contacted || 0
  const polls       = status?.poll_attempts || 0
  const isWaiting   = agentStatus === 'requests_sent' && reqSent > 0
  const isRunning   = ['pending','requests_sent','reply_received'].includes(agentStatus)

  return (
    <div className="mt-2 p-3 bg-slate-800/50 rounded-lg border border-slate-700">
      <div className="flex items-center justify-between mb-2">
        <span className="text-xs font-medium text-slate-300">{medicineName}</span>
        <span className="text-xs text-slate-500 font-mono">{session?.slice(0,8)}</span>
      </div>

      {/* Status */}
      {confirmed ? (
        <div className="space-y-1">
          <p className="text-xs text-emerald-400 font-medium">
            ✅ Order #{confirmed.order_id} confirmed!
          </p>
          <a href={`http://localhost:8000/api/orders/download-pdf/${confirmed.order_id}`}
             target="_blank" rel="noreferrer"
             className="text-xs text-indigo-400 hover:underline">
            📄 Download PDF
          </a>
        </div>
      ) : agentStatus === 'order_ready' ? (
        <div className="space-y-2">
          <p className="text-xs text-emerald-400">
            🎯 {status?.winner_wholesaler_name} — {formatINR(status?.winner_price)}/unit
          </p>
          <button onClick={handleConfirm}
            className="btn-primary text-xs py-1 px-3">
            ✅ Confirm Order
          </button>
        </div>
      ) : agentStatus === 'in_stock' ? (
        <p className="text-xs text-emerald-400">✅ Already in stock</p>
      ) : agentStatus === 'no_wholesalers' ? (
        <p className="text-xs text-red-400">❌ No wholesalers found</p>
      ) : agentStatus === 'timed_out' ? (
        <p className="text-xs text-amber-400">⏰ Timed out</p>
      ) : isRunning ? (
        <div>
          <p className="text-xs text-slate-400 pulse mb-2">
            {agentStatus === 'pending'        && '🔍 Checking stock...'}
            {agentStatus === 'requests_sent'  && `📤 Waiting for reply... (Poll #${polls})`}
            {agentStatus === 'reply_received' && '📩 Parsing reply...'}
          </p>

          {/* Reply panel — shown when waiting */}
          {isWaiting && !showReply && (
            <button onClick={() => setShowReply(true)}
              className="btn-secondary text-xs py-1 px-3">
              📱 Reply as Wholesaler
            </button>
          )}

          {isWaiting && showReply && (
            <div className="space-y-2 mt-2 p-2 bg-slate-900 rounded-lg border border-slate-700">
              <div>
                <label className="label">Wholesaler</label>
                <select className="input text-xs py-1"
                  value={selW?.id || ''}
                  onChange={e => setSelW(wholesalers.find(w => w.id === +e.target.value))}>
                  {wholesalers.map(w => (
                    <option key={w.id} value={w.id}>{w.name}</option>
                  ))}
                </select>
              </div>
              <div className="flex gap-2">
                <button onClick={() => setAvailable(true)}
                  className={`flex-1 py-1 rounded text-xs font-medium border transition-all
                    ${available
                      ? 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30'
                      : 'bg-slate-800 text-slate-400 border-slate-700'}`}>
                  Yes ✅
                </button>
                <button onClick={() => setAvailable(false)}
                  className={`flex-1 py-1 rounded text-xs font-medium border transition-all
                    ${!available
                      ? 'bg-red-500/15 text-red-400 border-red-500/30'
                      : 'bg-slate-800 text-slate-400 border-slate-700'}`}>
                  No ❌
                </button>
              </div>
              {available && (
                <div>
                  <label className="label">Price (₹)</label>
                  <input className="input text-xs py-1" type="number"
                    value={price} onChange={e => setPrice(+e.target.value)} />
                </div>
              )}
              <div className="flex gap-2">
                <button onClick={handleSend} disabled={sending || reqId === 0}
                  className="btn-primary text-xs py-1 px-3">
                  {sending ? 'Sending...' : reqId === 0 ? 'Loading...' : '📤 Send'}
                </button>
                <button onClick={() => setShowReply(false)}
                  className="btn-secondary text-xs py-1 px-3">
                  Cancel
                </button>
              </div>
            </div>
          )}
        </div>
      ) : (
        <p className="text-xs text-slate-500 pulse">Starting agent...</p>
      )}
    </div>
  )
}

// ── Main Prescription page ────────────────────────────────────
export default function Prescription() {
  const [file,       setFile]       = useState(null)
  const [preview,    setPreview]    = useState(null)
  const [customer,   setCustomer]   = useState('')
  const [processing, setProcessing] = useState(false)
  const [result,     setResult]     = useState(null)
  const [history,    setHistory]    = useState([])
  const [histLoaded, setHistLoaded] = useState(false)
  // sessions: { medicineName: sessionId }
  const [sessions,   setSessions]   = useState({})
  const fileRef = useRef()

  const handleFile = (f) => {
    if (!f) return
    setFile(f)
    setResult(null)
    setSessions({})
    const reader = new FileReader()
    reader.onload = e => setPreview(e.target.result)
    reader.readAsDataURL(f)
  }

  const handleDrop = (e) => {
    e.preventDefault()
    const f = e.dataTransfer.files[0]
    if (f) handleFile(f)
  }

  const handleUpload = async () => {
    if (!file) { toast.error('Select a prescription image first'); return }
    setProcessing(true)
    setResult(null)
    setSessions({})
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
    } finally {
      setProcessing(false)
    }
  }

  const handleOrderOne = async (medName) => {
    try {
      const r = await startOrder({ medicine_name: medName, quantity: 5 })
      const sid = r.data.session_id
      setSessions(s => ({ ...s, [medName]: sid }))
      toast.success(`🤖 Agent started for ${medName}`)
    } catch {
      toast.error(`Failed to order ${medName}`)
    }
  }

  const handleOrderAll = async () => {
    const missing = (result?.medicines || []).filter(m => !m.in_stock)
    for (const med of missing) {
      await handleOrderOne(med.medicine_name)
      await new Promise(r => setTimeout(r, 500)) // small delay between starts
    }
  }

  const handleReset = () => {
    setFile(null)
    setPreview(null)
    setResult(null)
    setSessions({})
    setCustomer('')
  }

  const loadHistory = async () => {
    if (histLoaded) return
    try {
      const r = await getPrescriptions()
      setHistory(r.data.prescriptions || [])
      setHistLoaded(true)
    } catch {}
  }

  const outOfStock = (result?.medicines || []).filter(m => !m.in_stock)
  const anyOrdering = outOfStock.some(m => sessions[m.medicine_name])

  return (
    <div className="fade-in">
      <h1 className="text-2xl font-bold text-white mb-1">📋 Prescription Reader</h1>
      <p className="text-sm text-slate-400 mb-6">
        Upload a prescription photo — AI reads it and checks your stock automatically
      </p>

      {/* Upload area */}
      {!result && (
        <div className="card mb-4">
          <div
            className={`border-2 border-dashed rounded-xl p-10 text-center cursor-pointer
                        transition-colors duration-150 mb-4
                        ${file
                          ? 'border-indigo-500/50 bg-indigo-500/5'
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
                  Click or drag to upload prescription
                </p>
                <p className="text-xs text-slate-500">JPG, PNG supported</p>
              </>
            )}
          </div>

          {file && <p className="text-xs text-slate-400 mb-4 text-center">📎 {file.name}</p>}

          <div className="grid grid-cols-2 gap-3 mb-4">
            <div>
              <label className="label">Customer Name (optional)</label>
              <input className="input" placeholder="e.g. Rahul Sharma"
                value={customer} onChange={e => setCustomer(e.target.value)} />
            </div>
          </div>

          <div className="flex gap-2">
            <button onClick={handleUpload} disabled={!file || processing}
              className="btn-primary flex items-center gap-2">
              {processing
                ? <><span className="pulse">⏳</span> Processing...</>
                : <><FileText className="w-4 h-4" /> Read Prescription</>
              }
            </button>
            {file && (
              <button onClick={handleReset} className="btn-secondary">Clear</button>
            )}
          </div>
        </div>
      )}

      {/* Results */}
      {result && !processing && (
        <div className="fade-in">
          {/* Summary stats */}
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

          {/* Medicine list */}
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
                      <Clock className="w-3 h-3" /> Agent running
                    </span>
                  ) : (
                    <button onClick={() => handleOrderOne(med.medicine_name)}
                      className="btn-primary text-xs px-3 py-1.5 shrink-0">
                      Order
                    </button>
                  )}
                </div>

                {/* Agent tracker for this medicine */}
                {sessions[med.medicine_name] && (
                  <AgentTracker
                    session={sessions[med.medicine_name]}
                    medicineName={med.medicine_name}
                    quantity={5}
                  />
                )}
              </div>
            ))}
          </div>

          {/* Order all missing */}
          {outOfStock.length > 0 && !anyOrdering && (
            <div className="flex gap-2 mb-4">
              <button onClick={handleOrderAll} className="btn-primary flex items-center gap-2">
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
              🤖 Agents are running. Reply to each wholesaler using the panels above.
              When done, go to <strong>Order History</strong> to see confirmed orders.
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
        <button onClick={loadHistory}
          className="text-sm text-slate-400 hover:text-slate-200 mb-3 transition-colors">
          📚 View Prescription History
        </button>
        {histLoaded && history.length === 0 && (
          <p className="text-xs text-slate-500">No prescriptions yet.</p>
        )}
        {histLoaded && history.slice(0, 10).map(rx => {
          const meds   = rx.extracted_medicines || []
          const inStk  = meds.filter(m => m.in_stock).length
          const outStk = meds.filter(m => !m.in_stock).length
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
