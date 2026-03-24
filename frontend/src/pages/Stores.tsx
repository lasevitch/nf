import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { storeApi } from '../services/api'
import { Store } from '../types'
import { Plus, Edit2, Trash2, X, Store as StoreIcon } from 'lucide-react'

export default function Stores() {
  const qc = useQueryClient()
  const [showForm, setShowForm] = useState(false)
  const [editing, setEditing] = useState<Store | null>(null)
  const [form, setForm] = useState({ name: '', cnpj: '', manager_emails: '', group_name: '' })

  const { data: stores, isLoading } = useQuery<Store[]>({
    queryKey: ['stores'],
    queryFn: () => storeApi.list().then(r => r.data),
  })

  const saveMutation = useMutation({
    mutationFn: (data: object) => editing
      ? storeApi.update(editing.id, data)
      : storeApi.create(data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['stores'] })
      setShowForm(false)
      setEditing(null)
      setForm({ name: '', cnpj: '', manager_emails: '', group_name: '' })
    },
  })

  const deleteMutation = useMutation({
    mutationFn: (id: number) => storeApi.delete(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['stores'] }),
  })

  const openEdit = (store: Store) => {
    setEditing(store)
    setForm({
      name: store.name,
      cnpj: store.cnpj,
      manager_emails: store.manager_emails.join(', '),
      group_name: store.group_name || '',
    })
    setShowForm(true)
  }

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    const emails = form.manager_emails.split(',').map(e => e.trim()).filter(Boolean)
    saveMutation.mutate({
      name: form.name,
      cnpj: form.cnpj,
      manager_emails: emails,
      group_name: form.group_name || null,
    })
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Lojas</h1>
          <p className="text-gray-500 text-sm">{stores?.length ?? 0} loja(s) cadastrada(s)</p>
        </div>
        <button onClick={() => { setShowForm(true); setEditing(null) }} className="btn-primary flex items-center gap-2">
          <Plus size={16} /> Nova Loja
        </button>
      </div>

      {/* Form */}
      {showForm && (
        <div className="card mb-6 border-2 border-hering-red/20">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-semibold">{editing ? 'Editar Loja' : 'Nova Loja'}</h2>
            <button onClick={() => setShowForm(false)}><X size={18} /></button>
          </div>
          <form onSubmit={handleSubmit} className="grid grid-cols-2 gap-4">
            <div>
              <label className="text-xs font-medium text-gray-600 block mb-1">Nome da Loja</label>
              <input
                value={form.name} onChange={e => setForm(f => ({ ...f, name: e.target.value }))}
                required className="w-full border border-gray-300 rounded px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-hering-red"
                placeholder="Ex: Hering Store Shopping X"
              />
            </div>
            <div>
              <label className="text-xs font-medium text-gray-600 block mb-1">CNPJ</label>
              <input
                value={form.cnpj} onChange={e => setForm(f => ({ ...f, cnpj: e.target.value }))}
                required disabled={!!editing}
                className="w-full border border-gray-300 rounded px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-hering-red disabled:bg-gray-50"
                placeholder="00.000.000/0001-00"
              />
            </div>
            <div className="col-span-2">
              <label className="text-xs font-medium text-gray-600 block mb-1">E-mails do Gerente (separados por vírgula)</label>
              <input
                value={form.manager_emails}
                onChange={e => setForm(f => ({ ...f, manager_emails: e.target.value }))}
                className="w-full border border-gray-300 rounded px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-hering-red"
                placeholder="gerente@loja.com, outro@loja.com"
              />
            </div>
            <div>
              <label className="text-xs font-medium text-gray-600 block mb-1">Grupo (opcional)</label>
              <input
                value={form.group_name} onChange={e => setForm(f => ({ ...f, group_name: e.target.value }))}
                className="w-full border border-gray-300 rounded px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-hering-red"
                placeholder="default"
              />
            </div>
            <div className="col-span-2 flex justify-end gap-2">
              <button type="button" onClick={() => setShowForm(false)} className="btn-secondary text-sm">Cancelar</button>
              <button type="submit" disabled={saveMutation.isPending} className="btn-primary text-sm">
                {saveMutation.isPending ? 'Salvando...' : 'Salvar'}
              </button>
            </div>
          </form>
          {saveMutation.isError && (
            <p className="text-red-600 text-sm mt-2">{(saveMutation.error as any)?.response?.data?.detail || 'Erro ao salvar'}</p>
          )}
        </div>
      )}

      {/* List */}
      {isLoading ? (
        <div className="text-center py-12 text-gray-400">Carregando...</div>
      ) : (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {stores?.map(store => (
            <div key={store.id} className="card hover:shadow-md transition-shadow">
              <div className="flex items-start justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 bg-hering-dark rounded-lg flex items-center justify-center">
                    <StoreIcon size={18} className="text-white" />
                  </div>
                  <div>
                    <p className="font-semibold text-gray-900">{store.name}</p>
                    <p className="text-xs font-mono text-gray-500">{store.cnpj}</p>
                  </div>
                </div>
                <div className="flex gap-1">
                  <button onClick={() => openEdit(store)} className="p-1.5 text-gray-400 hover:text-gray-600 hover:bg-gray-100 rounded">
                    <Edit2 size={14} />
                  </button>
                  <button
                    onClick={() => confirm('Desativar esta loja?') && deleteMutation.mutate(store.id)}
                    className="p-1.5 text-gray-400 hover:text-red-600 hover:bg-red-50 rounded"
                  >
                    <Trash2 size={14} />
                  </button>
                </div>
              </div>
              {store.manager_emails.length > 0 && (
                <div className="mt-3 pt-3 border-t border-gray-100">
                  <p className="text-xs text-gray-500 mb-1">E-mails do gerente:</p>
                  {store.manager_emails.map(e => (
                    <span key={e} className="text-xs bg-gray-100 text-gray-700 px-2 py-0.5 rounded mr-1">{e}</span>
                  ))}
                </div>
              )}
              {store.group_name && (
                <p className="text-xs text-gray-400 mt-2">Grupo: {store.group_name}</p>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
