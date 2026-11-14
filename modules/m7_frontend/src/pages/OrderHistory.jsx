import { useState, useEffect } from 'react'
import { Package, Store, Plus, Edit2, Trash2, Save, X } from 'lucide-react'
import {
  getOrders, updateOrderStatus, getWholesalers,
  addWholesaler, addInventory, checkStock,
  searchMedicines, formatINR, getPdfUrl, BASE
} from '../api'
import toast from 'react-hot-toast'

// ── Status badge ──────────────────────────────────────────────
function StatusBadge({ status }) {
  const map = {
    confirmed: 'badge-blue',
    delivered: 'badge-green',
    cancelled: 'badge-red',
  }
  const labels = {
    confirmed: '✅ Confirmed',
    delivered: '📦 Delivered',
    cancelled: '❌ Cancelled',
  }
  return (
    <span className={map[status] || 'badge-gray'}>
      {labels[status] || status}
    </span>
  )
}

// ── Auto-add to inventory on delivery ─────────────────────────
async function addDeliveredToInventory(order) {
  try {
    const existing = await checkStock(order.medicine_name)
    const exp = new Date(Date.now() + 730 * 86400000).toISOString().split('T')[0]

    if (existing.data?.found) {
      const newQty = existing.data.quantity + order.quantity
      // update quantity
      const inv = await import('../api').then(m => m.updateInventory)
      await inv(existing.data.medicine_id, { quantity: newQty })
      toast.success(
        `📦 ${order.medicine_name} qty updated: ${existing.data.quantity} → ${newQty}`
      )
    } else {
      // Look up salt from M1
      let salt = '', mfr = order.wholesaler_name
      try {
        const s = await searchMedicines(order.medicine_name, 1)
        const top = s.data?.results?.[0]
        if (top) { salt = top.salt_composition; mfr = top.manufacturer }
      } catch {}

      await addInventory({
        medicine_name:    order.medicine_name,
        salt_composition: salt,
        manufacturer:     mfr,
        quantity:         order.quantity,
        expiry_date:      exp,
        purchase_price:   order.price_per_unit,
        selling_price:    Math.round(order.price_per_unit * 1.25 * 100) / 100,
      })
      toast.success(
        `📦 ${order.medicine_name} added to inventory — ${order.quantity} units`
      )
    }
  } catch {
    toast.error('Could not update inventory automatically')
  }
}

// ── Wholesaler edit row ───────────────────────────────────────
function WholesalerRow({ w, onSaved, onDeleted }) {
  const [open,    setOpen]    = useState(false)
  const [editing, setEditing] = useState(false)
  const [form,    setForm]    = useState({
    name:            w.name,
    address:         w.address || '',
    whatsapp_number: w.whatsapp_number || '',
    email:           w.email || '',
    companies:       (w.companies || []).join('\n'),
  })
  const [saving, setSaving] = useState(false)

  const handleSave = async () => {
    setSaving(true)
    try {
      // Call the update via direct fetch since we added it to crud.py
      const resp = await fetch(`${BASE}/api/wholesalers/update/${w.id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name:            form.name,
          address:         form.address,
          whatsapp_number: form.whatsapp_number,
          email:           form.email,
          companies:       form.companies.split('\n').map(c => c.trim()).filter(Boolean),
        }),
      })
      if (resp.ok) {
        toast.success(`✅ ${form.name} updated!`)
        setEditing(false)
        onSaved()
      } else {
        toast.error('Failed to update wholesaler')
      }
    } catch {
      toast.error('Failed to update wholesaler')
    } finally {
      setSaving(false)
    }
  }

  const handleDelete = async () => {
    if (!confirm(`Delete ${w.name}?`)) return
    try {
      const resp = await fetch(`${BASE}/api/wholesalers/${w.id}`, {
        method: 'DELETE'
      })
      if (resp.ok) {
        toast.success(`Deleted ${w.name}`)
        onDeleted()
      } else {
        toast.error('Failed to delete wholesaler')
      }
    } catch {
      toast.error('Failed to delete wholesaler')
    }
  }

  return (
    <div className="card mb-2">
      {/* Header row */}
      <div className="flex items-center justify-between">
        <div className="flex-1 min-w-0 cursor-pointer" onClick={() => setOpen(v => !v)}>
          <p className="font-medium text-sm text-slate-800 dark:text-slate-100">{w.name}</p>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            📱 {w.whatsapp_number} · {w.companies?.length} companies
          </p>
        </div>
        <div className="flex gap-1.5 ml-3">
          <button
            onClick={() => { setEditing(v => !v); setOpen(true) }}
            aria-label="Edit wholesaler"
            className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-500 dark:text-slate-400
                       hover:text-indigo-600 dark:hover:text-indigo-400 transition-colors"
          >
            <Edit2 className="w-3.5 h-3.5" />
          </button>
          <button
            onClick={handleDelete}
            aria-label="Delete wholesaler"
            className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-500 dark:text-slate-400
                       hover:text-red-600 dark:hover:text-red-400 transition-colors"
          >
            <Trash2 className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* Expanded view */}
      {open && !editing && (
        <div className="mt-3 pt-3 border-t border-slate-200 dark:border-slate-800 fade-in">
          <div className="grid grid-cols-2 gap-x-6 gap-y-1 text-xs mb-2">
            <p><span className="text-slate-500 dark:text-slate-400">Address:</span>{' '}
               <span className="text-slate-700 dark:text-slate-200">{w.address || '—'}</span></p>
            <p><span className="text-slate-500 dark:text-slate-400">Email:</span>{' '}
               <span className="text-slate-700 dark:text-slate-200">{w.email || '—'}</span></p>
          </div>
          <p className="text-xs text-slate-500 dark:text-slate-400 mb-1">Companies stocked:</p>
          <div className="flex flex-wrap gap-1">
            {(w.companies || []).map((c, i) => (
              <span key={i} className="badge-gray">{c}</span>
            ))}
          </div>
        </div>
      )}

      {/* Edit form */}
      {editing && (
        <div className="mt-3 pt-3 border-t border-slate-200 dark:border-slate-800 fade-in">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 mb-3">
            <div>
              <label className="label">Name</label>
              <input className="input" value={form.name}
                onChange={e => setForm(f => ({...f, name: e.target.value}))} />
            </div>
            <div>
              <label className="label">WhatsApp</label>
              <input className="input" value={form.whatsapp_number}
                onChange={e => setForm(f => ({...f, whatsapp_number: e.target.value}))} />
            </div>
            <div>
              <label className="label">Address</label>
              <input className="input" value={form.address}
                onChange={e => setForm(f => ({...f, address: e.target.value}))} />
            </div>
            <div>
              <label className="label">Email</label>
              <input className="input" value={form.email}
                onChange={e => setForm(f => ({...f, email: e.target.value}))} />
            </div>
            <div className="sm:col-span-2">
              <label className="label">Companies (one per line)</label>
              <textarea className="input resize-none" rows={4}
                value={form.companies}
                onChange={e => setForm(f => ({...f, companies: e.target.value}))} />
            </div>
          </div>
          <div className="flex gap-2">
            <button onClick={handleSave} disabled={saving}
              className="btn-primary text-sm flex items-center gap-1.5">
              <Save className="w-3.5 h-3.5" />
              {saving ? 'Saving...' : 'Save Changes'}
            </button>
            <button onClick={() => setEditing(false)} className="btn-secondary text-sm">
              Cancel
            </button>
          </div>
        </div>
      )}
    </div>
  )
}

// ── Main page ─────────────────────────────────────────────────
export default function OrderHistory() {
  const [tab,         setTab]         = useState('orders')
  const [orders,      setOrders]      = useState([])
  const [wholesalers, setWholesalers] = useState([])
  const [loading,     setLoading]     = useState(true)
  const [showAddW,    setShowAddW]    = useState(false)
  const [newW,        setNewW]        = useState({
    name:'', address:'', whatsapp_number:'', email:'', companies:''
  })

  const loadOrders = async () => {
    try {
      const r = await getOrders()
      setOrders(r.data.orders || [])
    } catch { toast.error('Failed to load orders') }
    finally { setLoading(false) }
  }

  const loadWholesalers = async () => {
    try {
      const r = await getWholesalers()
      setWholesalers(r.data.wholesalers || [])
    } catch {}
  }

  useEffect(() => {
    loadOrders()
    loadWholesalers()
  }, [])

  const handleDeliver = async (order) => {
    try {
      await updateOrderStatus(order.id, 'delivered')
      await addDeliveredToInventory(order)
      loadOrders()
    } catch { toast.error('Failed to mark as delivered') }
  }

  const handleAddWholesaler = async (e) => {
    e.preventDefault()
    if (!newW.name || !newW.whatsapp_number || !newW.companies) {
      toast.error('Name, WhatsApp, and companies are required')
      return
    }
    try {
      await addWholesaler({
        name:            newW.name,
        address:         newW.address,
        whatsapp_number: newW.whatsapp_number,
        email:           newW.email,
        companies:       newW.companies.split('\n').map(c => c.trim()).filter(Boolean),
      })
      toast.success(`✅ ${newW.name} added!`)
      setShowAddW(false)
      setNewW({ name:'', address:'', whatsapp_number:'', email:'', companies:'' })
      loadWholesalers()
    } catch { toast.error('Failed to add wholesaler') }
  }

  const totalAmt  = orders.reduce((s, o) => s + o.total_amount, 0)
  const thisMonth = orders.filter(o =>
    o.created_at?.slice(0,7) === new Date().toISOString().slice(0,7)
  ).length
  const active = orders.filter(o => o.status === 'confirmed').length

  if (loading) return (
    <div className="space-y-3 fade-in">
      {[1,2,3].map(i => <div key={i} className="card animate-pulse h-16" />)}
    </div>
  )

  return (
    <div className="fade-in">
      <h1 className="text-2xl font-bold text-slate-800 dark:text-slate-100 mb-1">📜 Order History</h1>
      <p className="text-sm text-slate-500 dark:text-slate-400 mb-6">Track orders and manage wholesalers</p>

      {/* Tabs */}
      <div className="flex gap-1 mb-6 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800
                      rounded-xl p-1 w-fit shadow-sm">
        {['orders','wholesalers'].map(t => (
          <button key={t} onClick={() => setTab(t)}
            className={`px-4 py-1.5 rounded-lg text-sm font-medium transition-all duration-150
              ${tab === t
                ? 'bg-indigo-600 text-white shadow-sm'
                : 'text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:hover:text-slate-100'
              }`}>
            {t === 'orders' ? '📦 Orders' : '🏪 Wholesalers'}
          </button>
        ))}
      </div>

      {/* ── ORDERS TAB ── */}
      {tab === 'orders' && (
        <>
          {/* Stats */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-6">
            {[
              { label: 'Total Orders',  val: orders.length },
              { label: 'This Month',    val: thisMonth },
              { label: 'Total Spent',   val: formatINR(totalAmt) },
              { label: 'Active Orders', val: active },
            ].map(s => (
              <div key={s.label} className="card text-center">
                <p className="text-xl font-bold text-slate-800 dark:text-slate-100">{s.val}</p>
                <p className="text-xs text-slate-500 dark:text-slate-400">{s.label}</p>
              </div>
            ))}
          </div>

          {orders.length === 0 ? (
            <div className="card text-center py-12">
              <Package className="w-10 h-10 text-slate-400 dark:text-slate-600 mx-auto mb-3" />
              <p className="text-slate-500 dark:text-slate-400 text-sm">No orders yet.</p>
            </div>
          ) : (
            <div className="space-y-3">
              {orders.map(order => (
                <div key={order.id} className="card hover:border-slate-300 dark:hover:border-slate-700 transition-colors">
                  <div className="flex items-start gap-4">
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 mb-1 flex-wrap">
                        <span className="font-semibold text-slate-800 dark:text-slate-100 text-sm">
                          #{order.id} — {order.medicine_name}
                        </span>
                        <StatusBadge status={order.status} />
                      </div>
                      <p className="text-xs text-slate-500 dark:text-slate-400 mb-0.5">
                        🏪 {order.wholesaler_name} · 📦 {order.quantity} units ·
                        💰 {formatINR(order.price_per_unit)}/unit ·
                        💳 {formatINR(order.total_amount)}
                      </p>
                      <p className="text-xs text-slate-500 dark:text-slate-400">
                        📅 {order.created_at?.slice(0,16)}
                        {order.delivered_at &&
                          ` · ✅ Delivered: ${order.delivered_at.slice(0,16)}`}
                      </p>
                    </div>

                    <div className="flex flex-col gap-2 shrink-0 items-end">
                      {order.pdf_available && (
                        <a
                          href={getPdfUrl(order.id)}
                          target="_blank"
                          rel="noreferrer"
                          className="badge-blue hover:bg-indigo-500/20 
                                     cursor-pointer transition-colors"
                        >
                          📄 PDF
                        </a>
                      )}
                      {order.status === 'confirmed' && (
                        <button
                          onClick={() => handleDeliver(order)}
                          className="btn-secondary text-xs py-1 px-3"
                        >
                          📦 Mark Delivered
                        </button>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </>
      )}

      {/* ── WHOLESALERS TAB ── */}
      {tab === 'wholesalers' && (
        <>
          <div className="flex items-center justify-between mb-4">
            <p className="text-sm text-slate-500 dark:text-slate-400">
              {wholesalers.length} wholesaler(s) in system
            </p>
            <button
              onClick={() => setShowAddW(v => !v)}
              className="btn-primary flex items-center gap-2 text-sm"
            >
              <Plus className="w-4 h-4" />
              Add Wholesaler
            </button>
          </div>

          {/* Add form */}
          {showAddW && (
            <div className="card mb-4 border-indigo-500/30 fade-in">
              <h3 className="font-semibold text-slate-800 dark:text-slate-100 mb-3 flex items-center gap-2">
                <Plus className="w-4 h-4 text-indigo-500 dark:text-indigo-400" />
                Add New Wholesaler
              </h3>
              <form onSubmit={handleAddWholesaler}>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 mb-3">
                  <div>
                    <label className="label">Wholesaler Name *</label>
                    <input className="input" placeholder="e.g. Apollo Pharma Distributors"
                      value={newW.name}
                      onChange={e => setNewW(w => ({...w, name: e.target.value}))} />
                  </div>
                  <div>
                    <label className="label">WhatsApp Number *</label>
                    <input className="input" placeholder="e.g. 919876543210"
                      value={newW.whatsapp_number}
                      onChange={e => setNewW(w => ({...w, whatsapp_number: e.target.value}))} />
                  </div>
                  <div>
                    <label className="label">Address</label>
                    <input className="input" placeholder="e.g. Shop 4, Chandni Chowk, Delhi"
                      value={newW.address}
                      onChange={e => setNewW(w => ({...w, address: e.target.value}))} />
                  </div>
                  <div>
                    <label className="label">Email</label>
                    <input className="input" placeholder="e.g. orders@apollodist.com"
                      value={newW.email}
                      onChange={e => setNewW(w => ({...w, email: e.target.value}))} />
                  </div>
                  <div className="sm:col-span-2">
                    <label className="label">Companies Stocked * (one per line)</label>
                    <textarea className="input resize-none" rows={3}
                      placeholder="e.g.&#10;Cipla&#10;Sun Pharma&#10;Micro Labs"
                      value={newW.companies}
                      onChange={e => setNewW(w => ({...w, companies: e.target.value}))} />
                  </div>
                </div>
                <div className="flex gap-2">
                  <button type="submit" className="btn-primary text-sm">
                    ➕ Save Wholesaler
                  </button>
                  <button type="button" onClick={() => setShowAddW(false)}
                    className="btn-secondary text-sm">
                    Cancel
                  </button>
                </div>
              </form>
            </div>
          )}

          {/* Wholesaler list */}
          {wholesalers.length === 0 ? (
            <div className="card text-center py-12">
              <Store className="w-10 h-10 text-slate-400 dark:text-slate-600 mx-auto mb-3" />
              <p className="text-slate-500 dark:text-slate-400 text-sm">No wholesalers registered yet.</p>
            </div>
          ) : (
            wholesalers.map(w => (
              <WholesalerRow
                key={w.id}
                w={w}
                onSaved={loadWholesalers}
                onDeleted={loadWholesalers}
              />
            ))
          )}
        </>
      )}
    </div>
  )
}
