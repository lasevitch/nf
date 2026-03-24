import { useQuery } from '@tanstack/react-query'
import { invoiceApi } from '../services/api'
import { InvoiceStats, InvoiceSummary } from '../types'
import { AlertTriangle, CheckCircle, Clock, TrendingDown, FileText } from 'lucide-react'
import { Link } from 'react-router-dom'
import { format } from 'date-fns'
import { ptBR } from 'date-fns/locale'

function fmtMoney(v: number) {
  return v.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })
}

function StatusBadge({ status, divergPrice, divergTerm }: {
  status: string; divergPrice: boolean; divergTerm: boolean
}) {
  if (status === 'divergence' || divergPrice || divergTerm) {
    return <span className="badge-divergence">Divergência</span>
  }
  if (status === 'ok') return <span className="badge-ok">Conforme</span>
  return <span className="badge-pending">Pendente</span>
}

export default function Dashboard() {
  const { data: stats } = useQuery<InvoiceStats>({
    queryKey: ['invoice-stats'],
    queryFn: () => invoiceApi.stats().then(r => r.data),
  })

  const { data: recent } = useQuery<InvoiceSummary[]>({
    queryKey: ['invoices-recent'],
    queryFn: () => invoiceApi.list({ limit: 5 }).then(r => r.data),
  })

  const statCards = [
    {
      label: 'Total de NFs',
      value: stats?.total ?? '-',
      icon: FileText,
      color: 'text-blue-600',
      bg: 'bg-blue-50',
    },
    {
      label: 'Divergências de Preço',
      value: stats?.divergencias_preco ?? '-',
      icon: AlertTriangle,
      color: 'text-red-600',
      bg: 'bg-red-50',
    },
    {
      label: 'Divergências de Prazo',
      value: stats?.divergencias_prazo ?? '-',
      icon: Clock,
      color: 'text-orange-600',
      bg: 'bg-orange-50',
    },
    {
      label: 'Valor Total Divergente',
      value: stats ? fmtMoney(stats.valor_total_divergencia) : '-',
      icon: TrendingDown,
      color: 'text-red-700',
      bg: 'bg-red-50',
    },
  ]

  return (
    <div>
      <h1 className="text-2xl font-bold text-gray-900 mb-1">Dashboard</h1>
      <p className="text-gray-500 text-sm mb-6">Visão geral das notas fiscais</p>

      {/* Alerta de divergência */}
      {stats && stats.divergencias_preco > 0 && (
        <div className="bg-red-50 border border-red-200 rounded-xl p-4 mb-6 flex items-start gap-3">
          <AlertTriangle className="text-red-600 mt-0.5 shrink-0" size={20} />
          <div>
            <p className="font-semibold text-red-800">
              {stats.divergencias_preco} nota(s) com divergência de preço detectada(s)
            </p>
            <p className="text-sm text-red-600 mt-0.5">
              Valor total em divergência: <strong>{fmtMoney(stats.valor_total_divergencia)}</strong>
            </p>
            <Link to="/invoices?status=divergence" className="text-sm text-red-700 underline mt-1 inline-block">
              Ver notas divergentes →
            </Link>
          </div>
        </div>
      )}

      {/* Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        {statCards.map(({ label, value, icon: Icon, color, bg }) => (
          <div key={label} className="card">
            <div className={`w-10 h-10 rounded-lg ${bg} flex items-center justify-center mb-3`}>
              <Icon className={color} size={20} />
            </div>
            <p className="text-2xl font-bold text-gray-900">{value}</p>
            <p className="text-sm text-gray-500 mt-0.5">{label}</p>
          </div>
        ))}
      </div>

      {/* Notas recentes */}
      <div className="card">
        <div className="flex items-center justify-between mb-4">
          <h2 className="font-semibold text-gray-900">Notas Fiscais Recentes</h2>
          <Link to="/invoices" className="text-sm text-hering-red hover:underline">Ver todas</Link>
        </div>

        {!recent || recent.length === 0 ? (
          <div className="text-center py-8 text-gray-400">
            <FileText size={40} className="mx-auto mb-2 opacity-40" />
            <p>Nenhuma nota fiscal importada ainda</p>
            <Link to="/invoices" className="text-sm text-hering-red hover:underline mt-2 inline-block">
              Importar NFs →
            </Link>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-gray-100">
                  <th className="text-left py-2 px-1 text-gray-500 font-medium">NF</th>
                  <th className="text-left py-2 px-1 text-gray-500 font-medium">Loja</th>
                  <th className="text-left py-2 px-1 text-gray-500 font-medium">Emissão</th>
                  <th className="text-right py-2 px-1 text-gray-500 font-medium">Valor</th>
                  <th className="text-left py-2 px-1 text-gray-500 font-medium">Status</th>
                </tr>
              </thead>
              <tbody>
                {recent.map(inv => (
                  <tr key={inv.id} className="border-b border-gray-50 hover:bg-gray-50">
                    <td className="py-2.5 px-1">
                      <Link to={`/invoices/${inv.id}`} className="text-hering-red font-medium hover:underline">
                        {inv.numero_nf}
                      </Link>
                    </td>
                    <td className="py-2.5 px-1 text-gray-600">
                      <div>{inv.destinatario_nome || '-'}</div>
                      <div className="text-xs text-gray-400 font-mono">{inv.destinatario_cnpj}</div>
                    </td>
                    <td className="py-2.5 px-1 text-gray-600">
                      {format(new Date(inv.data_emissao), 'dd/MM/yyyy', { locale: ptBR })}
                    </td>
                    <td className="py-2.5 px-1 text-right font-medium">
                      {fmtMoney(inv.valor_total_nf)}
                    </td>
                    <td className="py-2.5 px-1">
                      <StatusBadge
                        status={inv.status}
                        divergPrice={inv.tem_divergencia_preco}
                        divergTerm={inv.tem_divergencia_prazo}
                      />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
