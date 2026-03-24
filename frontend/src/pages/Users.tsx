import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { authApi } from '../services/api'
import { User } from '../types'
import { Plus, Trash2, X, Shield, Store } from 'lucide-react'
import { useAuth } from '../contexts/AuthContext'

export default function Users() {
  const qc = useQueryClient()
  const { user: me } = useAuth()
  const [showForm, setShowForm] = useState(false)
  const [form, setForm] = useState({ name: '', email: '', password: '', role: 'store', cnpj: '' })
  const [msg, setMsg] = useState('')

  const { data: users, isLoading } = useQuery<User[]>({
    queryKey: ['users'],
    queryFn: () => authApi.listUsers().then(r => r.data),
  })

  const createMutation = useMutation({
    mutationFn: (data: object) => authApi.createUser(data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['users'] })
      setShowForm(false)
      setForm({ name: '', email: '', password: '', role: 'store', cnpj: '' })
      setMsg('Usuário criado com sucesso')
    },
    onError: (e: any) => setMsg('Erro: ' + (e?.response?.data?.detail || e.message)),
  })

  const deleteMutation = useMutation({
    mutationFn: (id: number) => authApi.deleteUser(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['users'] }),
  })

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    setMsg('')
    createMutation.mutate({
      name: form.name,
      email: form.email,
      password: form.password,
      role: form.role,
      cnpj: form.role === 'store' ? form.cnpj : null,
    })
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Usuários</h1>
          <p className="text-gray-500 text-sm">{users?.length ?? 0} usuário(s)</p>
        </div>
        <button onClick={() => setShowForm(true)} className="btn-primary flex items-center gap-2">
          <Plus size={16} /> Novo Usuário
        </button>
      </div>

      {msg && (
        <div className={`rounded-lg px-4 py-3 mb-4 text-sm ${msg.startsWith('Erro') ? 'bg-red-50 text-red-700 border border-red-200' : 'bg-green-50 text-green-700 border border-green-200'}`}>
          {msg}
        </div>
      )}

      {showForm && (
        <div className="card mb-6 border-2 border-hering-red/20">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-semibold">Novo Usuário</h2>
            <button onClick={() => setShowForm(false)}><X size={18} /></button>
          </div>
          <form onSubmit={handleSubmit} className="grid grid-cols-2 gap-4">
            <div>
              <label className="text-xs font-medium text-gray-600 block mb-1">Nome</label>
              <input value={form.name} onChange={e => setForm(f => ({ ...f, name: e.target.value }))}
                required className="w-full border border-gray-300 rounded px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-hering-red" />
            </div>
            <div>
              <label className="text-xs font-medium text-gray-600 block mb-1">E-mail</label>
              <input type="email" value={form.email} onChange={e => setForm(f => ({ ...f, email: e.target.value }))}
                required className="w-full border border-gray-300 rounded px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-hering-red" />
            </div>
            <div>
              <label className="text-xs font-medium text-gray-600 block mb-1">Senha</label>
              <input type="password" value={form.password} onChange={e => setForm(f => ({ ...f, password: e.target.value }))}
                required minLength={6} className="w-full border border-gray-300 rounded px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-hering-red" />
            </div>
            <div>
              <label className="text-xs font-medium text-gray-600 block mb-1">Tipo de Acesso</label>
              <select value={form.role} onChange={e => setForm(f => ({ ...f, role: e.target.value }))}
                className="w-full border border-gray-300 rounded px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-hering-red">
                <option value="admin">Administrador (acesso total)</option>
                <option value="store">Gerente de Loja (acesso por CNPJ)</option>
              </select>
            </div>
            {form.role === 'store' && (
              <div className="col-span-2">
                <label className="text-xs font-medium text-gray-600 block mb-1">CNPJ da Loja</label>
                <input value={form.cnpj} onChange={e => setForm(f => ({ ...f, cnpj: e.target.value }))}
                  required={form.role === 'store'}
                  placeholder="00.000.000/0001-00"
                  className="w-full border border-gray-300 rounded px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-hering-red" />
              </div>
            )}
            <div className="col-span-2 flex justify-end gap-2">
              <button type="button" onClick={() => setShowForm(false)} className="btn-secondary text-sm">Cancelar</button>
              <button type="submit" disabled={createMutation.isPending} className="btn-primary text-sm">
                {createMutation.isPending ? 'Criando...' : 'Criar Usuário'}
              </button>
            </div>
          </form>
        </div>
      )}

      {isLoading ? (
        <div className="text-center py-12 text-gray-400">Carregando...</div>
      ) : (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {users?.filter(u => u.is_active).map(user => (
            <div key={user.id} className="card flex items-center gap-3">
              <div className={`w-10 h-10 rounded-full flex items-center justify-center text-white font-bold ${user.role === 'admin' ? 'bg-hering-dark' : 'bg-blue-500'}`}>
                {user.name.charAt(0).toUpperCase()}
              </div>
              <div className="flex-1 min-w-0">
                <p className="font-medium text-gray-900 truncate">{user.name}</p>
                <p className="text-xs text-gray-500 truncate">{user.email}</p>
                <div className="flex items-center gap-1 mt-0.5">
                  {user.role === 'admin' ? (
                    <span className="text-xs text-gray-600 flex items-center gap-0.5"><Shield size={10} /> Admin</span>
                  ) : (
                    <span className="text-xs text-gray-600 flex items-center gap-0.5">
                      <Store size={10} /> {user.cnpj || 'Gerente'}
                    </span>
                  )}
                </div>
              </div>
              {user.id !== me?.id && (
                <button
                  onClick={() => confirm(`Desativar ${user.name}?`) && deleteMutation.mutate(user.id)}
                  className="p-1.5 text-gray-400 hover:text-red-600 hover:bg-red-50 rounded"
                >
                  <Trash2 size={14} />
                </button>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
