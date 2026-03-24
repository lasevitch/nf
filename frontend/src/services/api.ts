import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      window.location.href = '/login'
    }
    return Promise.reject(err)
  },
)

export default api

// Auth
export const authApi = {
  login: (email: string, password: string) =>
    api.post('/auth/login', new URLSearchParams({ username: email, password })),
  me: () => api.get('/auth/me'),
  listUsers: () => api.get('/auth/users'),
  createUser: (data: object) => api.post('/auth/users', data),
  updateUser: (id: number, data: object) => api.put(`/auth/users/${id}`, data),
  deleteUser: (id: number) => api.delete(`/auth/users/${id}`),
}

// Invoices
export const invoiceApi = {
  list: (params?: object) => api.get('/invoices/', { params }),
  stats: () => api.get('/invoices/stats'),
  get: (id: number) => api.get(`/invoices/${id}`),
  uploadXml: (file: File, colecao?: string, groupName?: string) => {
    const form = new FormData()
    form.append('file', file)
    const params: Record<string, string> = {}
    if (colecao) params.colecao = colecao
    if (groupName) params.group_name = groupName
    return api.post('/invoices/upload-xml', form, { params })
  },
  validate: (invoiceId: number, colecao: string, groupName = 'default') =>
    api.post(`/invoices/${invoiceId}/validate`, { invoice_id: invoiceId, colecao, group_name: groupName }),
  fetchFromEmail: (daysBack = 30, colecao?: string) =>
    api.post('/invoices/fetch-from-email', { days_back: daysBack, colecao }),
  delete: (id: number) => api.delete(`/invoices/${id}`),
}

// Stores
export const storeApi = {
  list: () => api.get('/stores/'),
  get: (id: number) => api.get(`/stores/${id}`),
  create: (data: object) => api.post('/stores/', data),
  update: (id: number, data: object) => api.put(`/stores/${id}`, data),
  delete: (id: number) => api.delete(`/stores/${id}`),
}

// Price Tables
export const priceTableApi = {
  list: (params?: object) => api.get('/price-tables/', { params }),
  collections: () => api.get('/price-tables/collections'),
  importCsv: (collection: string, file: File) => {
    const form = new FormData()
    form.append('file', file)
    return api.post('/price-tables/import-csv', form, { params: { collection } })
  },
  importXlsx: (collection: string, file: File) => {
    const form = new FormData()
    form.append('file', file)
    return api.post('/price-tables/import-xlsx', form, { params: { collection } })
  },
  discountConfigs: () => api.get('/price-tables/discount-configs'),
  createDiscountConfig: (data: object) => api.post('/price-tables/discount-configs', data),
  updateDiscountConfig: (id: number, data: object) => api.put(`/price-tables/discount-configs/${id}`, data),
}

// Reports
export const reportApi = {
  auditPdfUrl: (params?: Record<string, string>) => {
    const token = localStorage.getItem('token')
    const q = new URLSearchParams({ ...(params || {}), token: token || '' })
    return `/api/reports/audit-pdf?${q}`
  },
  storeArrivalPdfUrl: (storeId: number, colecao?: string) => {
    const token = localStorage.getItem('token')
    const q = new URLSearchParams({ token: token || '' })
    if (colecao) q.set('colecao', colecao)
    return `/api/reports/store-arrival-pdf/${storeId}?${q}`
  },
  sendAuditEmail: (params?: object) => api.get('/reports/audit-pdf', { params: { ...params, send_email: true } }),
  sendAllStoreReports: (colecao?: string) =>
    api.post('/reports/send-all-store-reports', null, { params: colecao ? { colecao } : {} }),
  parseCatalog: (file: File) => {
    const form = new FormData()
    form.append('file', file)
    return api.post('/reports/parse-catalog', form)
  },
}
