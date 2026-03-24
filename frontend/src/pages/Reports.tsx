import { useState, useRef } from 'react'
import { useQuery, useMutation } from '@tanstack/react-query'
import { reportApi, storeApi, priceTableApi } from '../services/api'
import { Store } from '../types'
import { Download, Send, FileText, Upload } from 'lucide-react'
import { useAuth } from '../contexts/AuthContext'

export default function Reports() {
  const { isAdmin } = useAuth()
  const [auditCnpj, setAuditCnpj] = useState('')
  const [auditColecao, setAuditColecao] = useState('')
  const [sendEmailMsg, setSendEmailMsg] = useState('')
  const catalogRef = useRef<HTMLInputElement>(null)
  const [catalogResult, setCatalogResult] = useState<any>(null)
  const [catalogLoading, setCatalogLoading] = useState(false)

  const { data: stores } = useQuery<Store[]>({
    queryKey: ['stores'],
    queryFn: () => storeApi.list().then(r => r.data),
  })

  const { data: collections } = useQuery<string[]>({
    queryKey: ['collections'],
    queryFn: () => priceTableApi.collections().then(r => r.data),
  })

  const sendAuditMutation = useMutation({
    mutationFn: () => reportApi.sendAuditEmail({ cnpj: auditCnpj || undefined, colecao: auditColecao || undefined }),
    onSuccess: (res) => setSendEmailMsg(res.data.message || 'Enviado com sucesso'),
    onError: (e: any) => setSendEmailMsg('Erro: ' + (e?.response?.data?.detail || e.message)),
  })

  const sendAllMutation = useMutation({
    mutationFn: () => reportApi.sendAllStoreReports(auditColecao || undefined),
    onSuccess: (res) => setSendEmailMsg(`Enviado para ${res.data.length} loja(s)`),
    onError: (e: any) => setSendEmailMsg('Erro: ' + (e?.response?.data?.detail || e.message)),
  })

  const handleCatalog = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    setCatalogLoading(true)
    setCatalogResult(null)
    try {
      const res = await reportApi.parseCatalog(file)
      setCatalogResult(res.data)
    } catch (err: any) {
      setCatalogResult({ error: err?.response?.data?.detail || 'Erro ao processar catálogo' })
    } finally {
      setCatalogLoading(false)
      if (catalogRef.current) catalogRef.current.value = ''
    }
  }

  return (
    <div>
      <h1 className="text-2xl font-bold text-gray-900 mb-1">Relatórios</h1>
      <p className="text-gray-500 text-sm mb-6">Geração e envio de relatórios de conferência</p>

      {/* Filtros comuns */}
      <div className="card mb-6">
        <h3 className="font-semibold text-gray-800 mb-3">Filtros</h3>
        <div className="flex flex-wrap gap-3">
          <div>
            <label className="text-xs font-medium text-gray-600 block mb-1">Coleção</label>
            <select value={auditColecao} onChange={e => setAuditColecao(e.target.value)}
              className="border border-gray-300 rounded px-2 py-1.5 text-sm focus:outline-none focus:ring-1 focus:ring-hering-red">
              <option value="">Todas as coleções</option>
              {collections?.map(c => <option key={c} value={c}>{c}</option>)}
            </select>
          </div>
          {isAdmin && (
            <div>
              <label className="text-xs font-medium text-gray-600 block mb-1">Filtrar por CNPJ</label>
              <input value={auditCnpj} onChange={e => setAuditCnpj(e.target.value)}
                placeholder="Todos os CNPJs"
                className="border border-gray-300 rounded px-2 py-1.5 text-sm focus:outline-none focus:ring-1 focus:ring-hering-red" />
            </div>
          )}
        </div>
      </div>

      {/* Relatório de auditoria */}
      <div className="card mb-6">
        <h3 className="font-semibold text-gray-800 mb-1 flex items-center gap-2">
          <FileText size={18} className="text-hering-red" />
          Relatório de Conferência (Auditoria)
        </h3>
        <p className="text-sm text-gray-500 mb-4">
          PDF com todas as NFs analisadas. Divergências em vermelho com valor esperado e valor cobrado.
        </p>
        <div className="flex flex-wrap gap-3">
          <a
            href={reportApi.auditPdfUrl({
              ...(auditCnpj ? { cnpj: auditCnpj } : {}),
              ...(auditColecao ? { colecao: auditColecao } : {}),
            })}
            target="_blank"
            className="btn-primary flex items-center gap-2 text-sm"
          >
            <Download size={16} /> Baixar PDF
          </a>
          {isAdmin && (
            <button
              onClick={() => sendAuditMutation.mutate()}
              disabled={sendAuditMutation.isPending}
              className="btn-secondary flex items-center gap-2 text-sm"
            >
              <Send size={16} />
              {sendAuditMutation.isPending ? 'Enviando...' : 'Enviar por E-mail'}
            </button>
          )}
        </div>
        {sendEmailMsg && (
          <p className={`text-sm mt-2 ${sendEmailMsg.startsWith('Erro') ? 'text-red-600' : 'text-green-700'}`}>
            {sendEmailMsg}
          </p>
        )}
      </div>

      {/* Relatórios por loja */}
      <div className="card mb-6">
        <h3 className="font-semibold text-gray-800 mb-1 flex items-center gap-2">
          <FileText size={18} className="text-blue-600" />
          Relatório de Chegada de Produtos (por Loja)
        </h3>
        <p className="text-sm text-gray-500 mb-4">
          PDF para a loja com a lista de produtos que vão chegar, com destaque nos itens com custo divergente.
        </p>

        {isAdmin && (
          <div className="mb-4">
            <button
              onClick={() => sendAllMutation.mutate()}
              disabled={sendAllMutation.isPending}
              className="btn-secondary flex items-center gap-2 text-sm"
            >
              <Send size={16} />
              {sendAllMutation.isPending ? 'Enviando...' : 'Enviar para Todas as Lojas'}
            </button>
          </div>
        )}

        <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
          {stores?.map(store => (
            <div key={store.id} className="flex items-center justify-between bg-gray-50 rounded-lg px-3 py-2">
              <div>
                <p className="text-sm font-medium text-gray-800">{store.name}</p>
                <p className="text-xs font-mono text-gray-400">{store.cnpj}</p>
              </div>
              <a
                href={reportApi.storeArrivalPdfUrl(store.id, auditColecao || undefined)}
                target="_blank"
                className="p-1.5 text-gray-500 hover:text-hering-red hover:bg-red-50 rounded"
                title="Baixar PDF"
              >
                <Download size={16} />
              </a>
            </div>
          ))}
        </div>
      </div>

      {/* Catálogo PDF */}
      {isAdmin && (
        <div className="card">
          <h3 className="font-semibold text-gray-800 mb-1 flex items-center gap-2">
            <Upload size={18} className="text-purple-600" />
            Parser de Catálogo Hering (PDF)
          </h3>
          <p className="text-sm text-gray-500 mb-4">
            Envie o PDF do catálogo da coleção para extrair as referências, descrições e grades de tamanho.
          </p>
          <input ref={catalogRef} type="file" accept=".pdf" className="hidden" onChange={handleCatalog} />
          <button onClick={() => catalogRef.current?.click()} disabled={catalogLoading}
            className="btn-secondary flex items-center gap-2 text-sm">
            <Upload size={16} />
            {catalogLoading ? 'Processando...' : 'Enviar Catálogo PDF'}
          </button>

          {catalogResult && (
            <div className="mt-4">
              {catalogResult.error ? (
                <p className="text-red-600 text-sm">{catalogResult.error}</p>
              ) : (
                <div>
                  <p className="text-green-700 font-medium text-sm mb-2">
                    {catalogResult.total} produto(s) encontrado(s) no catálogo
                  </p>
                  <div className="overflow-x-auto max-h-64 overflow-y-auto">
                    <table className="w-full text-xs">
                      <thead className="bg-gray-50 sticky top-0">
                        <tr>
                          <th className="text-left px-3 py-2 font-medium text-gray-600">Referência</th>
                          <th className="text-left px-3 py-2 font-medium text-gray-600">Descrição</th>
                          <th className="text-left px-3 py-2 font-medium text-gray-600">Cor</th>
                          <th className="text-left px-3 py-2 font-medium text-gray-600">Grades</th>
                          <th className="text-right px-3 py-2 font-medium text-gray-600">Pág.</th>
                        </tr>
                      </thead>
                      <tbody>
                        {catalogResult.products?.map((p: any, i: number) => (
                          <tr key={i} className="border-b border-gray-50">
                            <td className="px-3 py-1.5 font-mono font-medium">{p.reference}</td>
                            <td className="px-3 py-1.5 text-gray-600 max-w-xs truncate">{p.description}</td>
                            <td className="px-3 py-1.5 text-gray-500">{p.color || '—'}</td>
                            <td className="px-3 py-1.5 text-gray-500">{p.sizes?.join(', ') || '—'}</td>
                            <td className="px-3 py-1.5 text-right text-gray-400">{p.page}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
