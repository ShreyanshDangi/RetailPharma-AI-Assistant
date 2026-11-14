import { useState, useEffect } from 'react'
import { Package, Plus, Edit2, Trash2, AlertTriangle, ChevronDown, ChevronUp } from 'lucide-react'
import { getInventory, addInventory, updateInventory, deleteInventory, getAlerts, formatINR } from '../api'
import toast from 'react-hot-toast'

const TODAY = new Date().toISOString().split('T')[0]
const TWO_YEARS = new Date(Date.now() + 730 * 86400000).toISOString().split('T')[0]

function expiryLabel(daysLeft) {
  if (daysLeft < 0)  return { text: `EXPIRED (${Math.abs(daysLeft)}d ago)`, cls: 'badge-red' }
  if (daysLeft <= 30) return { text: `${daysLeft}d left`, cls: 'badge-amber' }
  return { text: `${daysLeft}d left`, cls: 'badge-green' }
}

function StatCard({ label, value, sub, warn }) {
  return (
    <div className={`card ${warn ? 'border-amber-500/30' : ''}`}>
      <p className="text-xs text-slate-500 dark:text-slate-400 mb-1">{label}</p>
      <p className={`text-2xl font-bold ${warn ? 'text-amber-500 dark:text-amber-400' : 'text-slate-800 dark:text-slate-100'}`}>{value}</p>
      {sub && <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">{sub}</p>}
    </div>
  )
}

export default function Inventory() {
  const [items,       setItems]       = useState([])
  const [alerts,      setAlerts]      = useState(null)
  const [loading,     setLoading]     = useState(true)
  const [showAdd,     setShowAdd]     = useState(false)
  const [editingId,   setEditingId]   = useState(null)
  const [editData,    setEditData]    = useState({})
  const [addData,     setAddData]     = useState({
    medicine_name:'', salt_composition:'', manufacturer:'',
    quantity:10, expiry_date: TWO_YEARS,
    purchase_price:0, selling_price:0,
  })

  const load = async () => {
    try {
      const [inv, al] = await Promise.all([getInventory(), getAlerts()])
      setItems(inv.data.items || [])
      setAlerts(al.data)
    } catch { toast.error('Failed to load inventory') }
    finally   { setLoading(false) }
  }

  useEffect(() => { load() }, [])

  const handleAdd = async (e) => {
    e.preventDefault()
    if (!addData.medicine_name) { toast.error('Medicine name required'); return }
    try {
      await addInventory(addData)
      toast.success(`✅ ${addData.medicine_name} added!`)
      setShowAdd(false)
      setAddData({ medicine_name:'', salt_composition:'', manufacturer:'',
                   quantity:10, expiry_date: TWO_YEARS, purchase_price:0, selling_price:0 })
      load()
    } catch { toast.error('Failed to add medicine') }
  }

  const startEdit = (item) => {
    setEditingId(item.id)
    setEditData({
      quantity:       item.quantity,
      purchase_price: item.purchase_price,
      selling_price:  item.selling_price,
      expiry_date:    item.expiry_date,
    })
  }

  const handleSave = async (id, name) => {
    try {
      await updateInventory(id, editData)
      toast.success(`✅ ${name} updated!`)
      setEditingId(null)
      load()
    } catch { toast.error('Failed to update') }
  }

  const handleDelete = async (id, name) => {
    if (!confirm(`Delete ${name}?`)) return
    try {
      await deleteInventory(id)
      toast.success(`Deleted ${name}`)
      load()
    } catch { toast.error('Failed to delete') }
  }

  const totalVal = items.reduce((s, i) => s + i.purchase_price * i.quantity, 0)
  const expCnt   = alerts?.expiry?.total    || 0
  const lowCnt   = alerts?.low_stock?.total || 0

  if (loading) return (
    <div className="space-y-3 fade-in">
      {[1,2,3].map(i => <div key={i} className="card animate-pulse h-16" />)}
    </div>
  )

  return (
    <div className="fade-in">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-slate-800 dark:text-slate-100 mb-1">📦 My Inventory</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">Manage your medicine stock</p>
        </div>
        <button onClick={() => setShowAdd(v => !v)} className="btn-primary flex items-center gap-2">
          <Plus className="w-4 h-4" />
          Add Medicine
        </button>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-6">
        <StatCard label="Total Medicines" value={items.length} />
        <StatCard label="Expiring Soon"   value={expCnt} warn={expCnt > 0} sub="within 30 days" />
        <StatCard label="Low Stock"       value={lowCnt} warn={lowCnt > 0} sub={`≤10 units`} />
        <StatCard label="Stock Value"     value={formatINR(totalVal)} />
      </div>

      {/* Alert banners */}
      {expCnt > 0 && (
        <div className="flex items-center gap-2 p-3 rounded-lg bg-amber-500/10
                        border border-amber-500/20 text-amber-600 dark:text-amber-400 text-sm mb-4">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          {alerts?.expiry?.message}
        </div>
      )}

      {/* Add form */}
      {showAdd && (
        <div className="card mb-5 border-indigo-500/30 fade-in">
          <h3 className="font-semibold text-slate-800 dark:text-slate-100 mb-4 flex items-center gap-2">
            <Plus className="w-4 h-4 text-indigo-500 dark:text-indigo-400" /> Add New Medicine
          </h3>
          <form onSubmit={handleAdd}>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 mb-3">
              <div>
                <label className="label">Medicine Name *</label>
                <input className="input" placeholder="e.g. Dolo 650 Tablet"
                  value={addData.medicine_name}
                  onChange={e => setAddData(d => ({...d, medicine_name: e.target.value}))} />
              </div>
              <div>
                <label className="label">Salt Composition</label>
                <input className="input" placeholder="e.g. Paracetamol (650mg)"
                  value={addData.salt_composition}
                  onChange={e => setAddData(d => ({...d, salt_composition: e.target.value}))} />
              </div>
              <div>
                <label className="label">Manufacturer</label>
                <input className="input" placeholder="e.g. Micro Labs Ltd"
                  value={addData.manufacturer}
                  onChange={e => setAddData(d => ({...d, manufacturer: e.target.value}))} />
              </div>
              <div>
                <label className="label">Quantity *</label>
                <input className="input" type="number" min="1"
                  value={addData.quantity}
                  onChange={e => setAddData(d => ({...d, quantity: +e.target.value}))} />
              </div>
              <div>
                <label className="label">Expiry Date *</label>
                <input className="input" type="date" min={TODAY}
                  value={addData.expiry_date}
                  onChange={e => setAddData(d => ({...d, expiry_date: e.target.value}))} />
              </div>
              <div>
                <label className="label">Purchase Price (₹)</label>
                <input className="input" type="number" min="0" step="0.01"
                  value={addData.purchase_price}
                  onChange={e => setAddData(d => ({...d, purchase_price: +e.target.value}))} />
              </div>
              <div>
                <label className="label">Selling Price (₹)</label>
                <input className="input" type="number" min="0" step="0.01"
                  value={addData.selling_price}
                  onChange={e => setAddData(d => ({...d, selling_price: +e.target.value}))} />
              </div>
            </div>
            <div className="flex gap-2">
              <button type="submit" className="btn-primary">➕ Add to Inventory</button>
              <button type="button" className="btn-secondary" onClick={() => setShowAdd(false)}>Cancel</button>
            </div>
          </form>
        </div>
      )}

      {/* Table */}
      {items.length === 0 ? (
        <div className="card text-center py-12">
          <Package className="w-10 h-10 text-slate-400 dark:text-slate-600 mx-auto mb-3" />
          <p className="text-slate-500 dark:text-slate-400 text-sm">Inventory is empty. Add medicines above.</p>
        </div>
      ) : (
        <div className="space-y-2">
          {items.map(item => {
            const exp   = expiryLabel(item.expires_in_days)
            const isEd  = editingId === item.id
            return (
              <div key={item.id} className="card hover:border-slate-300 dark:hover:border-slate-700 transition-colors">
                {!isEd ? (
                  <div className="flex items-center gap-4">
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 flex-wrap mb-1">
                        <span className="font-medium text-sm text-slate-800 dark:text-slate-100">{item.medicine_name}</span>
                        {item.is_low_stock && <span className="badge-amber">⬇ Low Stock</span>}
                      </div>
                      <p className="text-xs text-slate-500 dark:text-slate-400 truncate">{item.salt_composition}</p>
                    </div>
                    <div className="text-center min-w-[60px]">
                      <p className="text-sm font-semibold text-slate-800 dark:text-slate-100">{item.quantity}</p>
                      <p className="text-xs text-slate-500 dark:text-slate-400">units</p>
                    </div>
                    <span className={exp.cls}>{exp.text}</span>
                    <div className="text-right min-w-[80px]">
                      <p className="text-xs text-slate-500 dark:text-slate-400">Buy: {formatINR(item.purchase_price)}</p>
                      <p className="text-xs text-slate-500 dark:text-slate-400">Sell: {formatINR(item.selling_price)}</p>
                    </div>
                    <div className="flex gap-1.5">
                      <button onClick={() => startEdit(item)}
                        aria-label="Edit item"
                        className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-500 dark:text-slate-400
                                   hover:text-indigo-600 dark:hover:text-indigo-400 transition-colors">
                        <Edit2 className="w-3.5 h-3.5" />
                      </button>
                      <button onClick={() => handleDelete(item.id, item.medicine_name)}
                        aria-label="Delete item"
                        className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-500 dark:text-slate-400
                                   hover:text-red-600 dark:hover:text-red-400 transition-colors">
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </div>
                ) : (
                  <div className="fade-in">
                    <p className="font-medium text-sm text-slate-800 dark:text-slate-100 mb-3">{item.medicine_name}</p>
                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-3">
                      <div>
                        <label className="label">Quantity</label>
                        <input className="input" type="number" min="0"
                          value={editData.quantity}
                          onChange={e => setEditData(d => ({...d, quantity: +e.target.value}))} />
                      </div>
                      <div>
                        <label className="label">Expiry Date</label>
                        <input className="input" type="date"
                          value={editData.expiry_date}
                          onChange={e => setEditData(d => ({...d, expiry_date: e.target.value}))} />
                      </div>
                      <div>
                        <label className="label">Buy Price (₹)</label>
                        <input className="input" type="number" step="0.01"
                          value={editData.purchase_price}
                          onChange={e => setEditData(d => ({...d, purchase_price: +e.target.value}))} />
                      </div>
                      <div>
                        <label className="label">Sell Price (₹)</label>
                        <input className="input" type="number" step="0.01"
                          value={editData.selling_price}
                          onChange={e => setEditData(d => ({...d, selling_price: +e.target.value}))} />
                      </div>
                    </div>
                    <div className="flex gap-2">
                      <button onClick={() => handleSave(item.id, item.medicine_name)}
                        className="btn-primary text-sm">💾 Save</button>
                      <button onClick={() => setEditingId(null)}
                        className="btn-secondary text-sm">Cancel</button>
                    </div>
                  </div>
                )}
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
