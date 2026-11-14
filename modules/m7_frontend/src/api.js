import axios from 'axios'

export const BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000'

const api = axios.create({ baseURL: BASE, timeout: 30000 })

// ── MEDICINES (M1) ────────────────────────────────────────────
export const searchMedicines = (q, topK = 5) =>
  api.get('/api/medicines/search', { params: { q, top_k: topK } })

// ── INVENTORY (M2) ────────────────────────────────────────────
export const getInventory    = ()       => api.get('/api/inventory/all')
export const checkStock      = (name)   => api.get('/api/inventory/check', { params: { name } })
export const addInventory    = (data)   => api.post('/api/inventory/add', data)
export const updateInventory = (id, d)  => api.put(`/api/inventory/${id}`, d)
export const deleteInventory = (id)     => api.delete(`/api/inventory/${id}`)
export const getAlerts       = ()       => api.get('/api/inventory/alerts')
export const getExpiryAlerts = (days=30)=> api.get('/api/inventory/expiry-alerts', { params: { days } })

// ── WHOLESALERS (M3) ──────────────────────────────────────────
export const getWholesalers      = ()       => api.get('/api/wholesalers/all')
export const addWholesaler       = (data)   => api.post('/api/wholesalers/add', data)
export const deleteWholesaler    = (id)     => api.delete(`/api/wholesalers/${id}`)
export const getWholesalersByMed = (name)   => api.get('/api/wholesalers/for-medicine', { params: { name } })

// ── SIMULATOR (M3) ────────────────────────────────────────────
export const postSimulatorReply = (data) => api.post('/api/simulator/wholesaler-reply', data)
export const getSimulatorReplies= ()     => api.get('/api/simulator/replies')

// ── AGENT (M4) ───────────────────────────────────────────────
export const startOrder     = (data) => api.post('/api/agent/order', data)
export const getAgentStatus = (sid)  => api.get(`/api/agent/status/${sid}`)

// ── ORDERS (M5) ──────────────────────────────────────────────
export const getOrders      = ()        => api.get('/api/orders/all')
export const confirmOrder   = (reqId)   => api.post(`/api/orders/confirm/${reqId}`, {})
export const updateOrderStatus = (id, status) =>
  api.put(`/api/orders/${id}/status`, { new_status: status })
export const getPdfUrl      = (id)      => `${BASE}/api/orders/download-pdf/${id}`

// ── PRESCRIPTIONS (M6) ───────────────────────────────────────
export const uploadPrescription = (formData) =>
  api.post('/api/prescriptions/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 60000,
  })
export const getPrescriptions = () => api.get('/api/prescriptions/all')

// ── HEALTH ────────────────────────────────────────────────────
export const checkHealth = () => api.get('/health')

// ── HELPERS ───────────────────────────────────────────────────
export const formatINR = (amount) =>
  new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 2 })
    .format(amount)

export const scheduleColor = (schedule) => {
  const map = { OTC: 'badge-green', H: 'badge-blue', H1: 'badge-amber', X: 'badge-red' }
  return map[schedule?.toUpperCase()] || 'badge-gray'
}
