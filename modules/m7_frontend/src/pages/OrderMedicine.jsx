import { useState, useEffect, useRef } from 'react'
import { useLocation } from 'react-router-dom'
import { Store, Zap, X } from 'lucide-react'
import {
  getWholesalersByMed, startOrder, getAgentStatus,
  postSimulatorReply, getWholesalers, formatINR, confirmOrder, getPdfUrl, BASE
} from '../api'
import toast from 'react-hot-toast'

// ── Helper: get order_request_id from DB via API ──────────────
async function fetchOrderRequestId(sessionId) {
  try {
    const resp = await fetch(`${BASE}/api/agent/status/${sessionId}`)
    const data = await resp.json()
    // Try from order_request_ids in the session
    if (data.order_request_ids && data.order_request_ids.length > 0) {
      return data.order_request_ids[0]
    }
    // Fallback: query DB directly
    const dbResp = await fetch(`${BASE}/api/agent/sessions`)
    const dbData = await dbResp.json()
    return 0
  } catch {
    return 0
  }
}

// ── Wholesaler Modal ──────────────────────────────────────────
function WholesalerModal({ onClose, sessionId, medicineName, retailerQty }) {
  const [wholesalers, setWholesalers] = useState([])
  const [selectedW,   setSelectedW]  = useState(null)
  const [available,   setAvailable]  = useState(true)
  const [price,       setPrice]      = useState(85)
  const [message,     setMessage]    = useState('')
  const [sending,     setSending]    = useState(false)
  const [reqId,       setReqId]      = useState(0)

  useEffect(() => {
    // Load wholesalers
    getWholesalers().then(r => {
      const list = r.data.wholesalers || []
      setWholesalers(list)
      if (list.length > 0) setSelectedW(list[0])
    }).catch(() => {})

    // Get order_request_id from DB
    const getReqId = async () => {
      try {
        const resp = await fetch(
          `${BASE}/api/simulator/replies`
        )
        const data = await resp.json()
        // Not found from replies, try getting from order_requests table
        const dbResp = await fetch(
          `${BASE}/api/agent/status/${sessionId}`
        )
        const dbData = await dbResp.json()

        // The order_request_ids are stored in the session
        if (dbData.order_request_ids && dbData.order_request_ids.length > 0) {
          setReqId(dbData.order_request_ids[0])
          return
        }

        // Last resort — query DB directly via a custom endpoint
        const sqlResp = await fetch(
          `${BASE}/api/simulator/order-request-id?session_id=${sessionId}`
        )
        if (sqlResp.ok) {
          const sqlData = await sqlResp.json()
          setReqId(sqlData.order_request_id || 0)
        }
      } catch {}
    }
    getReqId()
  }, [sessionId])

  // Auto-generate message
  useEffect(() => {
    if (available) {
      setMessage(
        `haan bhai, ${medicineName} available hai. ` +
        `${retailerQty} strip de sakte hain. ${Math.round(price)} rupaye per strip.`
      )
    } else {
      setMessage(`nahi bhai, ${medicineName} abhi stock mein nahi hai.`)
    }
  }, [available, price, medicineName, retailerQty])

  const handleSend = async () => {
    if (!selectedW) { toast.error('No wholesaler selected'); return }

    // Get the most up to date reqId right before sending
    let finalReqId = reqId
    if (finalReqId === 0) {
      try {
        const resp = await fetch(
          `${BASE}/api/simulator/order-request-id?session_id=${sessionId}`
        )
        if (resp.ok) {
          const d = await resp.json()
          finalReqId = d.order_request_id || 0
        }
      } catch {}
    }

    if (finalReqId === 0) {
      toast.error('Waiting for agent to contact wholesalers... please try again in 3 seconds')
      return
    }

    setSending(true)
    try {
      await postSimulatorReply({
        wholesaler_id:    selectedW.id,
        order_request_id: finalReqId,
        medicine_name:    medicineName,
        available:        available,
        quantity:         retailerQty,
        price:            available ? price : 0,
        message:          message,
      })
      toast.success(`✅ Reply sent from ${selectedW.name}!`)
      onClose()
    } catch {
      toast.error('Failed to send reply. Please try again.')
    } finally {
      setSending(false)
    }
  }

  return (
    <div className="modal-overlay" onClick={e => e.target === e.currentTarget && onClose()}>
      <div className="modal-box">
        <div className="flex items-center justify-between mb-4">
          <h3 className="font-semibold text-slate-800 dark:text-slate-100 flex items-center gap-2">
            <Store className="w-4 h-4 text-indigo-500 dark:text-indigo-400" />
            Simulate Wholesaler Reply
          </h3>
          <button onClick={onClose} className="p-1 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-400 dark:text-slate-500 transition-colors">
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="space-y-4">
          {/* Wholesaler select */}
          <div>
            <label className="label">Wholesaler replying</label>
            <select className="input" value={selectedW?.id || ''}
              onChange={e => setSelectedW(wholesalers.find(w => w.id === +e.target.value))}>
              {wholesalers.map(w => (
                <option key={w.id} value={w.id}>{w.name}</option>
              ))}
            </select>
          </div>

          {/* Availability */}
          <div>
            <label className="label">Is the medicine available?</label>
            <div className="flex gap-3">
              <button onClick={() => setAvailable(true)}
                className={`flex-1 py-2 rounded-lg text-sm font-medium border transition-all
                  ${available
                    ? 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 border-emerald-500/30'
                    : 'bg-slate-100 dark:bg-slate-800 text-slate-500 dark:text-slate-400 border-slate-200 dark:border-slate-700'}`}>
                Yes ✅
              </button>
              <button onClick={() => setAvailable(false)}
                className={`flex-1 py-2 rounded-lg text-sm font-medium border transition-all
                  ${!available
                    ? 'bg-red-500/15 text-red-600 dark:text-red-400 border-red-500/30'
                    : 'bg-slate-100 dark:bg-slate-800 text-slate-500 dark:text-slate-400 border-slate-200 dark:border-slate-700'}`}>
                No ❌
              </button>
            </div>
          </div>

          {/* Price */}
          {available && (
            <div className="fade-in">
              <label className="label">Price per unit (₹)</label>
              <input className="input" type="number" min="0" step="0.5"
                value={price} onChange={e => setPrice(+e.target.value)} />
            </div>
          )}

          {/* Message */}
          <div>
            <label className="label">Reply message</label>
            <textarea className="input resize-none" rows={3}
              value={message} onChange={e => setMessage(e.target.value)} />
          </div>

          <div className="flex gap-2 pt-1">
            <button onClick={handleSend} disabled={sending || reqId === 0}
              className="btn-primary flex-1">
              {sending ? 'Sending...' : reqId === 0 ? 'Loading...' : '📤 Send Reply'}
            </button>
            <button onClick={onClose} className="btn-secondary">Cancel</button>
          </div>
        </div>
      </div>
    </div>
  )
}

// ── Main page ─────────────────────────────────────────────────
export default function OrderMedicine() {
  const location  = useLocation()
  const [medicine, setMedicine] = useState(location.state?.medicine || '')
  const [quantity, setQuantity] = useState(5)
  const [wResult,  setWResult]  = useState(null)
  const [wLoading, setWLoading] = useState(false)
  const [session,  setSession]  = useState(null)
  const [status,   setStatus]   = useState(null)
  const [showModal,setShowModal]= useState(false)
  const [confirmed,setConfirmed]= useState(null)
  const pollRef = useRef(null)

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

  const handleFindWholesalers = async () => {
    if (!medicine.trim()) { toast.error('Enter a medicine name first'); return }
    setWLoading(true)
    setWResult(null)
    try {
      const r = await getWholesalersByMed(medicine)
      setWResult(r.data)
    } catch { toast.error('Could not find wholesalers') }
    finally  { setWLoading(false) }
  }

  const handleStartOrder = async () => {
    if (!medicine.trim()) { toast.error('Enter a medicine name first'); return }
    clearInterval(pollRef.current)
    setStatus(null)
    setConfirmed(null)
    try {
      const r = await startOrder({ medicine_name: medicine, quantity })
      const sid = r.data.session_id
      setSession(sid)
      setStatus({ status: 'pending', wholesalers_contacted: 0, poll_attempts: 0 })
      toast.success('🤖 AI Agent started!')
    } catch { toast.error('Failed to start agent') }
  }

  const handleConfirm = async () => {
    const reqId = status?.winner_order_request_id
    if (!reqId) { toast.error('No order request ID found'); return }
    try {
      const r = await confirmOrder(reqId)
      setConfirmed(r.data)
      toast.success('✅ Order confirmed!')
      clearInterval(pollRef.current)
    } catch { toast.error('Failed to confirm order') }
  }

  const handleReset = () => {
    clearInterval(pollRef.current)
    setSession(null)
    setStatus(null)
    setConfirmed(null)
    setWResult(null)
    setMedicine('')
    setQuantity(5)
  }

  const agentStatus  = status?.status || 'pending'
  const reqSent      = status?.wholesalers_contacted || 0
  const polls        = status?.poll_attempts || 0
  const isWaiting    = agentStatus === 'requests_sent' && reqSent > 0
  const isProcessing = ['pending','requests_sent','reply_received'].includes(agentStatus)

  const loaderMsg = {
    pending:        `🔍 Checking your stock for ${medicine}...`,
    requests_sent:  `📤 Requests sent to ${reqSent} wholesaler(s). Waiting for reply...`,
    reply_received: '📩 Reply received! Parsing with AI...',
  }[agentStatus] || 'Processing...'

  return (
    <div className="fade-in">
      <h1 className="text-2xl font-bold text-slate-800 dark:text-slate-100 mb-1">🤖 Order Medicine — AI Agent</h1>
      <p className="text-sm text-slate-500 dark:text-slate-400 mb-6">
        The AI agent contacts wholesalers and waits for the first reply
      </p>

      {/* Input */}
      <div className="card mb-4">
        <div className="flex gap-3 mb-3">
          <div className="flex-1">
            <label className="label">Medicine Name</label>
            <input className="input" placeholder="e.g. Azithral 500 Tablet"
              value={medicine} onChange={e => setMedicine(e.target.value)} />
          </div>
          <div className="w-28">
            <label className="label">Quantity</label>
            <input className="input" type="number" min="1"
              value={quantity} onChange={e => setQuantity(+e.target.value)} />
          </div>
        </div>
        <div className="flex gap-2">
          <button onClick={handleFindWholesalers}
            className="btn-secondary flex items-center gap-2" disabled={wLoading}>
            <Store className="w-4 h-4" />
            {wLoading ? 'Finding...' : 'Find Wholesalers'}
          </button>
          <button onClick={handleStartOrder}
            className="btn-primary flex items-center gap-2"
            disabled={!!session && isProcessing}>
            <Zap className="w-4 h-4" />
            Start AI Ordering
          </button>
        </div>
      </div>

      {/* Wholesaler result */}
      {wResult && (
        <div className="card mb-4 fade-in">
          <p className="text-xs text-slate-500 dark:text-slate-400 mb-2">
            🏭 Manufacturer: <strong className="text-slate-800 dark:text-slate-100">{wResult.manufacturer}</strong>
            {' · '}{wResult.total_wholesalers} wholesaler(s) found
          </p>
          {(wResult.wholesalers || []).map(w => (
            <div key={w.id}
              className="flex items-center justify-between py-2
                         border-t border-slate-200 dark:border-slate-800 first:border-0">
              <div>
                <p className="text-sm font-medium text-slate-800 dark:text-slate-100">{w.name}</p>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  📍 {w.address} · 📱 {w.whatsapp_number}
                </p>
              </div>
              <span className="badge-gray">{w.companies?.length} companies</span>
            </div>
          ))}
          {wResult.total_wholesalers === 0 && (
            <p className="text-sm text-amber-500 dark:text-amber-400">
              No wholesalers found. Add them via Order History → Wholesalers.
            </p>
          )}
        </div>
      )}

      {/* Agent status */}
      {session && !confirmed && (
        <div className="card fade-in">
          {isProcessing ? (
            <>
              <div className="text-center py-8">
                <div className="text-4xl mb-3 pulse">⏳</div>
                <p className="font-semibold text-slate-800 dark:text-slate-100 mb-2">AI Agent is working...</p>
                <p className="text-sm text-slate-500 dark:text-slate-400 mb-2">{loaderMsg}</p>
                <p className="text-xs text-slate-400 dark:text-slate-500 font-mono">
                  Poll #{polls} · Session: {session}
                </p>
              </div>
              {isWaiting && (
                <div className="border-t border-slate-200 dark:border-slate-800 pt-4 text-center">
                  <button onClick={() => setShowModal(true)} className="btn-secondary">
                    📱 Reply as Wholesaler
                  </button>
                </div>
              )}
            </>
          ) : agentStatus === 'in_stock' ? (
            <div className="text-center py-6">
              <p className="text-emerald-500 dark:text-emerald-400 font-semibold text-lg mb-1">✅ Already in Stock!</p>
              <p className="text-slate-500 dark:text-slate-400 text-sm">
                {medicine} has {status?.stock_quantity} units. No order needed.
              </p>
            </div>
          ) : agentStatus === 'no_wholesalers' ? (
            <div className="text-center py-6">
              <p className="text-red-500 dark:text-red-400 font-semibold mb-1">❌ No Wholesalers Found</p>
              <p className="text-slate-500 dark:text-slate-400 text-sm">
                Add wholesalers via Order History → Wholesaler Management.
              </p>
            </div>
          ) : agentStatus === 'timed_out' ? (
            <div className="text-center py-6">
              <p className="text-amber-500 dark:text-amber-400 font-semibold mb-1">⏰ Timed Out</p>
              <p className="text-slate-500 dark:text-slate-400 text-sm">No reply within 10 minutes.</p>
            </div>
          ) : agentStatus === 'order_ready' ? (
            <div className="fade-in">
              <div className="text-center mb-4">
                <p className="text-emerald-500 dark:text-emerald-400 font-bold text-lg mb-1">🎯 Reply Received!</p>
                <p className="text-slate-800 dark:text-slate-100 font-semibold">{status.winner_wholesaler_name}</p>
                <p className="text-2xl font-bold text-indigo-600 dark:text-indigo-400 mt-2">
                  {formatINR(status.winner_price * quantity)}
                </p>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  {formatINR(status.winner_price)}/unit × {quantity} units
                </p>
              </div>
              <button onClick={handleConfirm} className="btn-primary w-full">
                ✅ Confirm Order & Generate PDF
              </button>
            </div>
          ) : null}

          {!isProcessing && (
            <div className="border-t border-slate-200 dark:border-slate-800 pt-3 mt-4 text-center">
              <button onClick={handleReset} className="btn-secondary text-sm">
                🔄 Start New Order
              </button>
            </div>
          )}
        </div>
      )}

      {/* Confirmed */}
      {confirmed && (
        <div className="card border-emerald-500/30 fade-in">
          <h3 className="font-bold text-emerald-500 dark:text-emerald-400 mb-3">
            ✅ Order #{confirmed.order_id} Confirmed!
          </h3>
          <div className="space-y-1 text-sm mb-4">
            <p><span className="text-slate-500 dark:text-slate-400">Medicine: </span>
               <span className="text-slate-800 dark:text-slate-100 font-medium">{confirmed.medicine_name}</span></p>
            <p><span className="text-slate-500 dark:text-slate-400">Wholesaler: </span>
               <span className="text-slate-800 dark:text-slate-100 font-medium">{confirmed.wholesaler_name}</span></p>
            <p><span className="text-slate-500 dark:text-slate-400">Total: </span>
               <span className="text-indigo-600 dark:text-indigo-400 font-bold">
                 {formatINR(confirmed.total_amount)}
               </span></p>
          </div>
          <div className="flex gap-2">
            <a href={getPdfUrl(confirmed.order_id)} target="_blank" rel="noreferrer"
              className="btn-primary text-sm">
              📄 Download PDF
            </a>
            <button onClick={handleReset} className="btn-secondary text-sm">
              🔄 New Order
            </button>
          </div>
        </div>
      )}

      {/* Modal */}
      {showModal && (
        <WholesalerModal
          onClose={() => setShowModal(false)}
          sessionId={session}
          medicineName={medicine}
          retailerQty={quantity}
        />
      )}
    </div>
  )
}
