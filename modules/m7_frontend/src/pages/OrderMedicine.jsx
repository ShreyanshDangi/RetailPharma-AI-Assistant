import { useState, useEffect, useRef } from 'react'
import { useLocation } from 'react-router-dom'
import { Bot, Store, Zap, X } from 'lucide-react'
import {
  getWholesalersByMed, startOrder, getAgentStatus,
  postSimulatorReply, getWholesalers, formatINR, confirmOrder, getPdfUrl
} from '../api'
import toast from 'react-hot-toast'

// ── Wholesaler Modal ──────────────────────────────────────────
function WholesalerModal({ onClose, sessionId, medicineName, retailerQty }) {
  const [wholesalers,   setWholesalers]   = useState([])
  const [selectedW,     setSelectedW]     = useState(null)
  const [available,     setAvailable]     = useState(true)
  const [price,         setPrice]         = useState(85)
  const [message,       setMessage]       = useState('')
  const [sending,       setSending]       = useState(false)
  const [orderReqId,    setOrderReqId]    = useState(0)

  useEffect(() => {
    getWholesalers().then(r => {
      const list = r.data.wholesalers || []
      setWholesalers(list)
      if (list.length > 0) setSelectedW(list[0])
    }).catch(() => {})

    // Get order_request_id from DB via status
    getAgentStatus(sessionId).then(r => {
      // we'll use session info; order_req_id comes after agent sets it
    }).catch(() => {})
  }, [sessionId])

  // Auto-generate message when availability or price changes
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
    setSending(true)
    try {
      // Get order request id from DB
      const resp = await fetch(`http://localhost:8000/api/agent/sessions`)
      const data = await resp.json()
      const session = (data.sessions || []).find(s => s.session_id === sessionId)

      // Fetch all replies to find the order_request_id
      const repliesResp = await fetch(`http://localhost:8000/api/simulator/replies`)
      const repliesData = await repliesResp.json()

      // Try to get order_request_id from DB directly
      let reqId = 0
      try {
        const dbResp = await fetch(`http://localhost:8000/api/agent/status/${sessionId}`)
        const dbData = await dbResp.json()
        reqId = dbData.winner_order_request_id || 0
      } catch {}

      // If still 0 — just send with 0 (the DB lookup in the backend handles it)
      await postSimulatorReply({
        wholesaler_id:    selectedW?.id || 1,
        order_request_id: reqId || orderReqId,
        medicine_name:    medicineName,
        available:        available,
        quantity:         retailerQty,
        price:            price,
        message:          message,
      })
      toast.success('✅ Reply sent! Agent detects within 10 seconds.')
      onClose()
    } catch {
      toast.error('Failed to send reply.')
    } finally {
      setSending(false)
    }
  }

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-box" onClick={e => e.stopPropagation()}>
        {/* Header */}
        <div className="flex items-center justify-between mb-4">
          <h2 className="font-bold text-white text-base">📱 Wholesaler Reply</h2>
          <button onClick={onClose} className="p-1 rounded-lg hover:bg-surface-800 text-slate-400">
            <X className="w-4 h-4" />
          </button>
        </div>

        <p className="text-xs text-slate-400 mb-4">
          The retailer needs <strong className="text-white">{retailerQty} units</strong> of{' '}
          <strong className="text-white">{medicineName}</strong>. Reply as the wholesaler.
        </p>

        <div className="space-y-4">
          {/* Wholesaler select */}
          <div>
            <label className="label">Wholesaler replying</label>
            <select
              className="input"
              value={selectedW?.id || ''}
              onChange={e => setSelectedW(wholesalers.find(w => w.id === +e.target.value))}
            >
              {wholesalers.map(w => (
                <option key={w.id} value={w.id}>{w.name}</option>
              ))}
            </select>
          </div>

          {/* Availability */}
          <div>
            <label className="label">Is the medicine available?</label>
            <div className="flex gap-3">
              <button
                onClick={() => setAvailable(true)}
                className={`flex-1 py-2 rounded-lg text-sm font-medium border transition-all
                  ${available
                    ? 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30'
                    : 'bg-surface-800 text-slate-400 border-surface-700 hover:border-surface-600'
                  }`}
              >
                Yes ✅
              </button>
              <button
                onClick={() => setAvailable(false)}
                className={`flex-1 py-2 rounded-lg text-sm font-medium border transition-all
                  ${!available
                    ? 'bg-red-500/15 text-red-400 border-red-500/30'
                    : 'bg-surface-800 text-slate-400 border-surface-700 hover:border-surface-600'
                  }`}
              >
                No ❌
              </button>
            </div>
          </div>

          {/* Price — only when available */}
          {available && (
            <div className="fade-in">
              <label className="label">Price per unit (₹)</label>
              <input
                className="input"
                type="number"
                min="0"
                step="0.5"
                value={price}
                onChange={e => setPrice(+e.target.value)}
              />
            </div>
          )}

          {/* Auto message */}
          <div>
            <label className="label">Reply message (auto-generated — edit if needed)</label>
            <textarea
              className="input resize-none"
              rows={3}
              value={message}
              onChange={e => setMessage(e.target.value)}
            />
          </div>

          {/* Buttons */}
          <div className="flex gap-2 pt-1">
            <button
              onClick={handleSend}
              disabled={sending}
              className="btn-primary flex-1"
            >
              {sending ? 'Sending...' : '📤 Send Reply'}
            </button>
            <button onClick={onClose} className="btn-secondary">
              Cancel
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}

// ── Main page ─────────────────────────────────────────────────
export default function OrderMedicine() {
  const location   = useLocation()
  const [medicine, setMedicine]  = useState(location.state?.medicine || '')
  const [quantity, setQuantity]  = useState(5)
  const [wResult,  setWResult]   = useState(null)
  const [wLoading, setWLoading]  = useState(false)
  const [session,  setSession]   = useState(null)   // { id, status_data }
  const [status,   setStatus]    = useState(null)
  const [showModal,setShowModal] = useState(false)
  const [confirmed,setConfirmed] = useState(null)
  const pollRef = useRef(null)

  // Start polling when session exists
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
    try {
      const r = await startOrder({ medicine_name: medicine, quantity })
      const sid = r.data.session_id
      setSession(sid)
      setStatus({ status: 'pending', wholesalers_contacted: 0, poll_attempts: 0 })
      setConfirmed(null)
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
      <h1 className="text-2xl font-bold text-white mb-1">🤖 Order Medicine — AI Agent</h1>
      <p className="text-sm text-slate-400 mb-6">
        The AI agent contacts wholesalers and waits for the first reply
      </p>

      {/* Input */}
      <div className="card mb-4">
        <div className="flex gap-3 mb-3">
          <div className="flex-1">
            <label className="label">Medicine Name</label>
            <input
              className="input"
              placeholder="e.g. Azithral 500 Tablet"
              value={medicine}
              onChange={e => setMedicine(e.target.value)}
            />
          </div>
          <div className="w-28">
            <label className="label">Quantity</label>
            <input
              className="input"
              type="number"
              min="1"
              value={quantity}
              onChange={e => setQuantity(+e.target.value)}
            />
          </div>
        </div>

        <div className="flex gap-2">
          <button onClick={handleFindWholesalers} className="btn-secondary flex items-center gap-2"
                  disabled={wLoading}>
            <Store className="w-4 h-4" />
            {wLoading ? 'Finding...' : 'Find Wholesalers'}
          </button>
          <button onClick={handleStartOrder} className="btn-primary flex items-center gap-2"
                  disabled={!!session && isProcessing}>
            <Zap className="w-4 h-4" />
            Start AI Ordering
          </button>
        </div>
      </div>

      {/* Wholesaler result */}
      {wResult && (
        <div className="card mb-4 fade-in">
          <p className="text-xs text-slate-400 mb-2">
            🏭 Manufacturer: <strong className="text-white">{wResult.manufacturer}</strong>
            {' · '}{wResult.total_wholesalers} wholesaler(s) found
          </p>
          {(wResult.wholesalers || []).map(w => (
            <div key={w.id} className="flex items-center justify-between py-2
                                        border-t border-surface-800 first:border-0">
              <div>
                <p className="text-sm font-medium text-white">{w.name}</p>
                <p className="text-xs text-slate-400">
                  📍 {w.address} · 📱 {w.whatsapp_number}
                </p>
              </div>
              <span className="badge-gray">{w.companies?.length} companies</span>
            </div>
          ))}
          {wResult.total_wholesalers === 0 && (
            <p className="text-sm text-amber-400">
              No wholesalers found for {wResult.manufacturer}.
              Add them via Order History → Wholesaler Management.
            </p>
          )}
        </div>
      )}

      {/* Agent status */}
      {session && !confirmed && (
        <div className="card fade-in">
          {isProcessing ? (
            <>
              {/* Loader card */}
              <div className="text-center py-8">
                <div className="text-4xl mb-3 pulse">⏳</div>
                <p className="font-semibold text-white mb-2">AI Agent is working...</p>
                <p className="text-sm text-slate-400 mb-2">{loaderMsg}</p>
                <p className="text-xs text-slate-500 font-mono">
                  Poll #{polls} · Session: {session}
                </p>
              </div>

              {/* Reply button */}
              {isWaiting && (
                <div className="border-t border-surface-800 pt-4 text-center">
                  <button
                    onClick={() => setShowModal(true)}
                    className="btn-secondary"
                  >
                    📱 Reply as Wholesaler
                  </button>
                </div>
              )}
            </>
          ) : agentStatus === 'in_stock' ? (
            <div className="text-center py-6">
              <p className="text-emerald-400 font-semibold text-lg mb-1">
                ✅ Already in Stock!
              </p>
              <p className="text-slate-400 text-sm">
                {medicine} has {status?.stock_quantity} units. No order needed.
              </p>
            </div>
          ) : agentStatus === 'no_wholesalers' ? (
            <div className="text-center py-6">
              <p className="text-red-400 font-semibold mb-1">❌ No Wholesalers Found</p>
              <p className="text-slate-400 text-sm">
                Add wholesalers via Order History → Wholesaler Management.
              </p>
            </div>
          ) : agentStatus === 'timed_out' ? (
            <div className="text-center py-6">
              <p className="text-amber-400 font-semibold mb-1">⏰ Timed Out</p>
              <p className="text-slate-400 text-sm">No reply within 10 minutes.</p>
            </div>
          ) : agentStatus === 'order_ready' ? (
            <div className="fade-in">
              <div className="text-center mb-4">
                <p className="text-emerald-400 font-bold text-lg mb-1">
                  🎯 Reply Received!
                </p>
                <p className="text-white font-semibold">
                  Winner: {status.winner_wholesaler_name}
                </p>
                <p className="text-2xl font-bold text-primary-400 mt-2">
                  {formatINR(status.winner_price * quantity)}
                </p>
                <p className="text-xs text-slate-400">
                  {formatINR(status.winner_price)}/unit × {quantity} units
                </p>
              </div>
              <button onClick={handleConfirm} className="btn-primary w-full">
                ✅ Confirm Order & Generate PDF
              </button>
            </div>
          ) : null}

          {/* Reset */}
          {!isProcessing && (
            <div className="border-t border-surface-800 pt-3 mt-4 text-center">
              <button onClick={handleReset} className="btn-secondary text-sm">
                🔄 Start New Order
              </button>
            </div>
          )}
        </div>
      )}

      {/* Confirmed order */}
      {confirmed && (
        <div className="card border-emerald-500/30 fade-in">
          <h3 className="font-bold text-emerald-400 mb-3">
            ✅ Order #{confirmed.order_id} Confirmed!
          </h3>
          <div className="space-y-1 text-sm mb-4">
            <p><span className="text-slate-400">Medicine:</span>{' '}
               <span className="text-white">{confirmed.medicine_name}</span></p>
            <p><span className="text-slate-400">Wholesaler:</span>{' '}
               <span className="text-white">{confirmed.wholesaler_name}</span></p>
            <p><span className="text-slate-400">Total:</span>{' '}
               <span className="text-primary-400 font-bold">
                 {formatINR(confirmed.total_amount)}
               </span></p>
          </div>
          <div className="flex gap-2">
            <a
              href={getPdfUrl(confirmed.order_id)}
              target="_blank"
              rel="noreferrer"
              className="btn-primary text-sm"
            >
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
