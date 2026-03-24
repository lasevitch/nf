import { useState, useRef } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { invoiceApi } from '../services/api'
import { InvoiceSummary } from '../types'
import { Link, useSearchParams } from 'react-router-dom'
import { Upload, RefreshCw, AlertTriangle, CheckCircle, Clock, Search } from 'lucide-react'
import { format } from 'date-fns'
import { ptBR } from 'date-fns/locale'
import { useAuth } from '../contexts/AuthContext'

function fmtMoney(v: number) {
  return v.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })
}

export default function Invoices() {
  const qc = useQueryClient()
  const { isAdmin } = useAuth()
  const [searchParams] = useSearchParams()
  const [statusFilter, setStatusFilter] = useState(searchParams.get('status') || '')
  const [cnpjFilter, setCnpjFilter] = useState('')
  const [uploadColecao, setUploadColecao] = useState('')
  const fileRef = useRef<HTMLInputElement>(null)
  const [uploading, setUploading] = useState(false)
  const [uploadMsg, setUploadMsg] = useState('')

  const { data: invoices, isLoading } = useQuery<InvoiceSummary[]>({
    queryKey: ['invoices', statusFilter, cnpjFilter],
    queryFn: () => invoiceApi.list({
      ...(statusFilter ? { status: statusFilter } : {}),
      ...(cnpjFilter ? { cnpj: cnpjFilter } : {}),
    }).then(r => r.data),
  })

  const fetchEmailMutation = useMutation({
    mutationFn: () => invoiceApi.fetchFromEmail(30),
    onSuccess: (res) => {
      setUploadMsg(res.data.message)
      setTimeout(() => qc.invalidateQueries({ queryKey: ['invoices'] }), 2000)
    },
  })

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files
    if (!files?.length) return
    setUploading(true)
    setUploadMsg('')
    let ok = 0, errors = 0
    for (const file of Array.from(files)) {
      try {
        await invoiceApi.uploadXml(file, uploadColecao || undefined)
        ok++
      } catch (err: any) {
        const msg = err?.response?.data?.detail || 'Erro'
        setUploadMsg(prev => prev + `\n${file.name}: ${msg}`)
        errors++
      }
    }
    setUploading(false)
    setUploadMsg(prev => `${ok} NF(s) importada(s)${errors ? `, ${errors} erro(s)` : ''}. ${prev}`)
    qc.invalidateQueries({ queryKey: ['invoices'] })
    if (fileRef.current) fileRef.current.value = ''
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Notas Fiscais</h1>
          <p className="text-gray-500 text-sm">{invoices?.length ?? 0} nota(s) encontrada(s)</p>
        </div>

        {isAdmin && (
          <div className="flex gap-2 flex-wrap">
            <button
              onClick={() => fetchEmailMutation.mutate()}
              disabled={fetchEmailMutation.isPending}
              className="btn-secondary flex items-center gap-2 text-sm"
            >
              <RefreshCw size={16} className={fetchEmailMutation.isPending ? 'animate-spin' : ''} />
              Buscar do E-mail
            </button>
            <button onClick={() => fileRef.current?.click()} disabled={uploading}
              className="btn-primary flex items-center gap-2 text-sm">
              <Upload size={16} />
              {uploading ? 'Importando...' : 'Upload XML'}
            </button>
          </div>
        )}
      </div>

      {/* Upload controls */}
      {isAdmin && (
        <div className="card mb-4 flex flex-wrap gap-3 items-center">
          <input
            ref={fileRef}
            type="file"
            accept=".xml"
            multiple
            className="hidden"
            onChange={handleFileUpload}
          />
          <div>
            <label className="text-xs font-medium text-gray-600">Coleção (para cruzar preços)</label>
            <input
              value={uploadColecao}
              onChange={e => setUploadColecao(e.target.value)}
              placeholder="Ex: Verão 2026"
              className="ml-2 border border-gray-300 rounded px-2 py-1 text-sm focus:outline-none focus:ring-1 focus:ring-hering-red"
            />
          </div>
          {uploadMsg && (
            <p className="text-sm text-gray-700 bg-gray-50 px-3 py-1.5 rounded-lg whitespace-pre-line">
              {uploadMsg}
            </p>
          )}
        </div>
      )}

      {/* Filters */}
      <div className="card mb-4 flex flex-wrap gap-3">
        <div className="flex items-center gap-2">
          <Search size={16} className="text-gray-400" />
          <input
            value={cnpjFilter}
            onChange={e => setCnpjFilter(e.target.value)}
            placeholder="Filtrar por CNPJ"
            className="border border-gray-300 rounded px-2 py-1.5 text-sm focus:outline-none focus:ring-1 focus:ring-hering-red"
          />
        </div>
        <select
          value={statusFilter}
          onChange={e => setStatusFilter(e.target.value)}
          className="border border-gray-300 rounded px-2 py-1.5 text-sm focus:outline-none focus:ring-1 focus:ring-hering-red"
        >
          <option value="">Todos os status</option>
          <option value="pending">Pendente</option>
          <option value="ok">Conforme</option>
          <option value="divergence">Com Divergência</option>
        </select>
        {(statusFilter || cnpjFilter) && (
          <button onClick={() => { setStatusFilter(''); setCnpjFilter('') }}
            className="text-sm text-gray-500 hover:text-gray-700 underline">
            Limpar filtros
          </button>
        )}
      </div>

      {/* Table */}
      <div className="card overflow-hidden p-0">
        {isLoading ? (
          <div className="text-center py-12 text-gray-400">Carregando...</div>
        ) : !invoices?.length ? (
          <div className="text-center py-12 text-gray-400">Nenhuma nota encontrada</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-gray-50 border-b border-gray-100">
                <tr>
                  <th className="text-left px-4 py-3 font-medium text-gray-600">NF</th>
                  <th className="text-left px-4 py-3 font-medium text-gray-600">CNPJ / Loja</th>
                  <th className="text-left px-4 py-3 font-medium text-gray-600">Emissão</th>
                  <th className="text-left px-4 py-3 font-medium text-gray-600">Vencimento</th>
                  <th className="text-right px-4 py-3 font-medium text-gray-600">Valor Total</th>
                  <th className="text-center px-4 py-3 font-medium text-gray-600">Status</th>
                </tr>
              </thead>
              <tbody>
                {invoices.map(inv => {
                  const hasDiv = inv.tem_divergencia_preco || inv.tem_divergencia_prazo
                  return (
                    <tr key={inv.id} className={`border-b border-gray-50 hover:bg-gray-50 ${hasDiv ? 'bg-red-50/30' : ''}`}>
                      <td className="px-4 py-3">
                        <Link to={`/invoices/${inv.id}`} className="text-hering-red font-mono font-medium hover:underline">
                          {inv.numero_nf}
                        </Link>
                      </td>
                      <td className="px-4 py-3">
                        <div className="font-medium text-gray-800">{inv.destinatario_nome || '—'}</div>
                        <div className="text-xs text-gray-400 font-mono">{inv.destinatario_cnpj}</div>
                      </td>
                      <td className="px-4 py-3 text-gray-600">
                        {format(new Date(inv.data_emissao), 'dd/MM/yyyy', { locale: ptBR })}
                      </td>
                      <td className="px-4 py-3 text-gray-600">
                        {inv.data_ultimo_vencimento
                          ? format(new Date(inv.data_ultimo_vencimento), 'dd/MM/yyyy', { locale: ptBR })
                          : '—'}
                        {inv.tem_divergencia_prazo && (
                          <Clock size={14} className="inline ml-1 text-orange-500" />
                        )}
                      </td>
                      <td className="px-4 py-3 text-right font-medium">{fmtMoney(inv.valor_total_nf)}</td>
                      <td className="px-4 py-3 text-center">
                        {hasDiv ? (
                          <span className="badge-divergence flex items-center gap-1 justify-center">
                            <AlertTriangle size={12} /> Divergência
                          </span>
                        ) : inv.status === 'ok' ? (
                          <span className="badge-ok flex items-center gap-1 justify-center">
                            <CheckCircle size={12} /> Conforme
                          </span>
                        ) : (
                          <span className="badge-pending">Pendente</span>
                        )}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
