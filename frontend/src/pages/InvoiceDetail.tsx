import { useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { invoiceApi, priceTableApi } from '../services/api'
import { Invoice } from '../types'
import { AlertTriangle, CheckCircle, ChevronLeft, Clock, RefreshCw } from 'lucide-react'
import { format } from 'date-fns'
import { ptBR } from 'date-fns/locale'

function fmtMoney(v?: number | null) {
  if (v == null) return '—'
  return v.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })
}

export default function InvoiceDetail() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const qc = useQueryClient()
  const [colecao, setColecao] = useState('')
  const [groupName, setGroupName] = useState('default')

  const { data: invoice, isLoading } = useQuery<Invoice>({
    queryKey: ['invoice', id],
    queryFn: () => invoiceApi.get(Number(id)).then(r => r.data),
  })

  const { data: collections } = useQuery<string[]>({
    queryKey: ['collections'],
    queryFn: () => priceTableApi.collections().then(r => r.data),
  })

  const validateMutation = useMutation({
    mutationFn: () => invoiceApi.validate(Number(id), colecao || invoice?.colecao || '', groupName),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['invoice', id] }),
  })

  if (isLoading) return <div className="text-center py-12 text-gray-400">Carregando...</div>
  if (!invoice) return <div className="text-center py-12 text-gray-400">Nota não encontrada</div>

  const hasDiv = invoice.tem_divergencia_preco || invoice.tem_divergencia_prazo
  const divergItems = invoice.items.filter(i => i.tem_divergencia)
  const totalDiverg = divergItems.reduce((acc, i) => acc + (i.divergencia_total || 0), 0)

  return (
    <div>
      {/* Header */}
      <div className="flex items-center gap-3 mb-6">
        <button onClick={() => navigate(-1)} className="text-gray-500 hover:text-gray-700">
          <ChevronLeft size={22} />
        </button>
        <div className="flex-1">
          <h1 className="text-xl font-bold text-gray-900">NF {invoice.numero_nf}</h1>
          <p className="text-gray-500 text-sm">{invoice.emitente_nome} → {invoice.destinatario_nome}</p>
        </div>
        {hasDiv ? (
          <span className="badge-divergence flex items-center gap-1.5 px-3 py-1.5">
            <AlertTriangle size={14} /> Divergência
          </span>
        ) : invoice.status === 'ok' ? (
          <span className="badge-ok flex items-center gap-1.5 px-3 py-1.5">
            <CheckCircle size={14} /> Conforme
          </span>
        ) : (
          <span className="badge-pending px-3 py-1.5">Pendente</span>
        )}
      </div>

      {/* Divergências em destaque */}
      {hasDiv && (
        <div className="bg-red-50 border border-red-200 rounded-xl p-4 mb-6">
          <h3 className="font-semibold text-red-800 flex items-center gap-2 mb-2">
            <AlertTriangle size={18} /> Divergências encontradas
          </h3>
          {invoice.tem_divergencia_prazo && (
            <div className="text-red-700 text-sm mb-1">
              <strong>Prazo incorreto:</strong> NF tem {invoice.prazo_dias_calculado} dias |
              Esperado: {invoice.prazo_esperado_dias} dias da data de emissão
            </div>
          )}
          {invoice.tem_divergencia_preco && (
            <div className="text-red-700 text-sm">
              <strong>{divergItems.length} item(s) com preço divergente</strong> |
              Valor total divergente: <strong>{fmtMoney(totalDiverg)}</strong>
              {totalDiverg > 0 ? ' cobrado a mais' : ' cobrado a menos'}
            </div>
          )}
        </div>
      )}

      {/* Info cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <div className="card">
          <p className="text-xs text-gray-500 mb-1">CNPJ Destinatário</p>
          <p className="font-mono text-sm font-medium">{invoice.destinatario_cnpj}</p>
        </div>
        <div className="card">
          <p className="text-xs text-gray-500 mb-1">Data de Emissão</p>
          <p className="font-medium">{format(new Date(invoice.data_emissao), 'dd/MM/yyyy', { locale: ptBR })}</p>
        </div>
        <div className={`card ${invoice.tem_divergencia_prazo ? 'border-red-300 bg-red-50' : ''}`}>
          <p className="text-xs text-gray-500 mb-1">Último Vencimento</p>
          <p className={`font-medium ${invoice.tem_divergencia_prazo ? 'text-red-700' : ''}`}>
            {invoice.data_ultimo_vencimento
              ? format(new Date(invoice.data_ultimo_vencimento), 'dd/MM/yyyy', { locale: ptBR })
              : '—'}
            {invoice.prazo_dias_calculado && (
              <span className="text-xs text-gray-500 ml-1">({invoice.prazo_dias_calculado}d)</span>
            )}
          </p>
          {invoice.tem_divergencia_prazo && (
            <p className="text-xs text-red-600 mt-0.5 flex items-center gap-1">
              <Clock size={11} /> Esperado: {invoice.prazo_esperado_dias} dias
            </p>
          )}
        </div>
        <div className="card">
          <p className="text-xs text-gray-500 mb-1">Valor Total NF</p>
          <p className="font-bold text-lg">{fmtMoney(invoice.valor_total_nf)}</p>
        </div>
      </div>

      {/* Parcelas */}
      {invoice.parcelas.length > 0 && (
        <div className="card mb-6">
          <h3 className="font-semibold text-gray-800 mb-3">Parcelas ({invoice.parcelas.length}x)</h3>
          <div className="flex flex-wrap gap-2">
            {invoice.parcelas.map((p, i) => (
              <div key={i} className="bg-gray-50 border border-gray-200 rounded-lg px-3 py-2 text-sm">
                <span className="font-medium text-gray-700">{p.numero || i+1}</span>
                <span className="text-gray-500 mx-1">·</span>
                <span>{format(new Date(p.vencimento), 'dd/MM/yyyy', { locale: ptBR })}</span>
                <span className="text-gray-500 mx-1">·</span>
                <span className="font-medium">{fmtMoney(p.valor)}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Validação */}
      <div className="card mb-6">
        <h3 className="font-semibold text-gray-800 mb-3">Validar contra tabela de preços</h3>
        <div className="flex flex-wrap gap-3 items-end">
          <div>
            <label className="text-xs font-medium text-gray-600 block mb-1">Coleção</label>
            <select
              value={colecao || invoice.colecao || ''}
              onChange={e => setColecao(e.target.value)}
              className="border border-gray-300 rounded px-2 py-1.5 text-sm focus:outline-none focus:ring-1 focus:ring-hering-red"
            >
              <option value="">Selecione a coleção</option>
              {collections?.map(c => <option key={c} value={c}>{c}</option>)}
            </select>
          </div>
          <div>
            <label className="text-xs font-medium text-gray-600 block mb-1">Grupo de Descontos</label>
            <input
              value={groupName}
              onChange={e => setGroupName(e.target.value)}
              className="border border-gray-300 rounded px-2 py-1.5 text-sm focus:outline-none focus:ring-1 focus:ring-hering-red"
              placeholder="default"
            />
          </div>
          <button
            onClick={() => validateMutation.mutate()}
            disabled={validateMutation.isPending}
            className="btn-primary flex items-center gap-2 text-sm"
          >
            <RefreshCw size={14} className={validateMutation.isPending ? 'animate-spin' : ''} />
            {validateMutation.isPending ? 'Validando...' : 'Validar'}
          </button>
        </div>
      </div>

      {/* Itens */}
      <div className="card overflow-hidden p-0">
        <div className="px-6 py-4 border-b border-gray-100">
          <h3 className="font-semibold text-gray-800">
            Itens da NF ({invoice.items.length})
            {divergItems.length > 0 && (
              <span className="ml-2 badge-divergence">{divergItems.length} divergente(s)</span>
            )}
          </h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-gray-50">
              <tr>
                <th className="text-left px-4 py-3 font-medium text-gray-600">SKU</th>
                <th className="text-left px-4 py-3 font-medium text-gray-600">Descrição</th>
                <th className="text-right px-4 py-3 font-medium text-gray-600">Qtd</th>
                <th className="text-right px-4 py-3 font-medium text-gray-600">Preço NF</th>
                <th className="text-right px-4 py-3 font-medium text-gray-600">Esperado</th>
                <th className="text-right px-4 py-3 font-medium text-gray-600">Diferença</th>
                <th className="text-right px-4 py-3 font-medium text-gray-600">Total Dif.</th>
              </tr>
            </thead>
            <tbody>
              {invoice.items.map(item => (
                <tr key={item.id} className={`border-b border-gray-50 ${item.tem_divergencia ? 'bg-red-50' : 'hover:bg-gray-50'}`}>
                  <td className="px-4 py-2.5 font-mono text-gray-700">{item.sku}</td>
                  <td className="px-4 py-2.5 text-gray-600 max-w-xs truncate">{item.descricao || '—'}</td>
                  <td className="px-4 py-2.5 text-right">{item.quantidade}</td>
                  <td className={`px-4 py-2.5 text-right font-medium ${item.tem_divergencia ? 'text-red-700' : ''}`}>
                    {fmtMoney(item.preco_unitario_nf)}
                  </td>
                  <td className="px-4 py-2.5 text-right text-gray-500">
                    {fmtMoney(item.preco_esperado)}
                  </td>
                  <td className={`px-4 py-2.5 text-right font-medium ${item.tem_divergencia ? 'text-red-700' : 'text-gray-400'}`}>
                    {item.divergencia_unitaria != null
                      ? (item.divergencia_unitaria >= 0 ? '+' : '') + fmtMoney(item.divergencia_unitaria)
                      : '—'}
                  </td>
                  <td className={`px-4 py-2.5 text-right font-bold ${item.tem_divergencia ? 'text-red-700' : 'text-gray-400'}`}>
                    {item.divergencia_total != null
                      ? (item.divergencia_total >= 0 ? '+' : '') + fmtMoney(item.divergencia_total)
                      : '—'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
