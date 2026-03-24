import { useState, useRef } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { priceTableApi } from '../services/api'
import { PriceTableItem, DiscountConfig } from '../types'
import { Upload, ChevronDown, ChevronUp, Settings } from 'lucide-react'

function fmtMoney(v: number) {
  return v.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })
}

export default function PriceTables() {
  const qc = useQueryClient()
  const [selectedCollection, setSelectedCollection] = useState('')
  const [skuFilter, setSkuFilter] = useState('')
  const [newCollection, setNewCollection] = useState('')
  const [showDiscounts, setShowDiscounts] = useState(false)
  const csvRef = useRef<HTMLInputElement>(null)
  const xlsxRef = useRef<HTMLInputElement>(null)
  const [importMsg, setImportMsg] = useState('')

  const { data: collections } = useQuery<string[]>({
    queryKey: ['collections'],
    queryFn: () => priceTableApi.collections().then(r => r.data),
  })

  const { data: prices, isLoading } = useQuery<PriceTableItem[]>({
    queryKey: ['prices', selectedCollection, skuFilter],
    queryFn: () => priceTableApi.list({
      ...(selectedCollection ? { collection: selectedCollection } : {}),
      ...(skuFilter ? { sku: skuFilter } : {}),
    }).then(r => r.data),
    enabled: !!(selectedCollection || skuFilter),
  })

  const { data: discountConfigs } = useQuery<DiscountConfig[]>({
    queryKey: ['discount-configs'],
    queryFn: () => priceTableApi.discountConfigs().then(r => r.data),
  })

  const handleImport = async (file: File, type: 'csv' | 'xlsx') => {
    const col = newCollection || selectedCollection
    if (!col) { setImportMsg('Informe a coleção antes de importar'); return }
    try {
      const res = type === 'csv'
        ? await priceTableApi.importCsv(col, file)
        : await priceTableApi.importXlsx(col, file)
      const { created, updated, errors } = res.data
      setImportMsg(`✓ ${created} criados, ${updated} atualizados${errors?.length ? `. Erros: ${errors.join('; ')}` : ''}`)
      qc.invalidateQueries({ queryKey: ['prices'] })
      qc.invalidateQueries({ queryKey: ['collections'] })
      if (col && !selectedCollection) setSelectedCollection(col)
    } catch (e: any) {
      setImportMsg('Erro: ' + (e?.response?.data?.detail || e.message))
    }
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Tabela de Preços</h1>
          <p className="text-gray-500 text-sm">Preços de tabela Hering por coleção</p>
        </div>
        <button
          onClick={() => setShowDiscounts(!showDiscounts)}
          className="btn-secondary flex items-center gap-2 text-sm"
        >
          <Settings size={16} /> Descontos
          {showDiscounts ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
        </button>
      </div>

      {/* Desconto configs */}
      {showDiscounts && discountConfigs && (
        <div className="card mb-6 bg-blue-50 border border-blue-100">
          <h3 className="font-semibold text-gray-800 mb-3">Configurações de Desconto</h3>
          <div className="grid gap-4 sm:grid-cols-2">
            {discountConfigs.map(dc => (
              <div key={dc.id} className="bg-white rounded-lg p-4 border border-blue-100">
                <p className="font-semibold text-gray-800">{dc.name}</p>
                <p className="text-xs text-gray-500 mb-3">Grupo: {dc.group_name}</p>
                <div className="grid grid-cols-2 gap-1 text-sm">
                  <span className="text-gray-600">PEX:</span><span className="font-medium">{dc.desconto_pex}%</span>
                  <span className="text-gray-600">Sell-in:</span><span className="font-medium">{dc.desconto_sell_in}%</span>
                  <span className="text-gray-600">Lucro Real:</span><span className="font-medium">{dc.desconto_lucro_real}%</span>
                  <span className="text-gray-600">Prazo base:</span><span className="font-medium">{dc.prazo_base_dias}d</span>
                  <span className="text-gray-600">Bônus sell-in:</span><span className="font-medium">+{dc.prazo_bonus_sell_in_dias}d</span>
                  <span className="text-gray-600">Prazo total:</span>
                  <span className="font-bold text-green-700">{dc.prazo_base_dias + dc.prazo_bonus_sell_in_dias}d</span>
                  <span className="text-gray-600">Indexador:</span><span className="font-medium">{dc.indexador_financeiro}%</span>
                  <span className="text-gray-600">Tolerância:</span><span className="font-medium">R$ {dc.tolerancia_preco}</span>
                </div>
                <div className="mt-3 pt-2 border-t border-gray-100 text-xs text-gray-500">
                  Desconto total aplicado: {((1-(1-dc.desconto_pex/100)*(1-dc.desconto_sell_in/100)*(1-dc.desconto_lucro_real/100))*100).toFixed(2)}%
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Import */}
      <div className="card mb-6">
        <h3 className="font-semibold text-gray-800 mb-3">Importar Tabela de Preços</h3>
        <div className="flex flex-wrap gap-3 items-end">
          <div>
            <label className="text-xs font-medium text-gray-600 block mb-1">Nome da Coleção</label>
            <input
              value={newCollection}
              onChange={e => setNewCollection(e.target.value)}
              placeholder="Ex: Verão 2026"
              className="border border-gray-300 rounded px-2 py-1.5 text-sm focus:outline-none focus:ring-1 focus:ring-hering-red"
            />
          </div>
          <div className="flex gap-2">
            <input ref={csvRef} type="file" accept=".csv" className="hidden"
              onChange={e => e.target.files?.[0] && handleImport(e.target.files[0], 'csv')} />
            <input ref={xlsxRef} type="file" accept=".xlsx,.xls" className="hidden"
              onChange={e => e.target.files?.[0] && handleImport(e.target.files[0], 'xlsx')} />
            <button onClick={() => csvRef.current?.click()} className="btn-secondary text-sm flex items-center gap-1.5">
              <Upload size={14} /> CSV
            </button>
            <button onClick={() => xlsxRef.current?.click()} className="btn-secondary text-sm flex items-center gap-1.5">
              <Upload size={14} /> Excel
            </button>
          </div>
        </div>
        <p className="text-xs text-gray-500 mt-2">
          Colunas obrigatórias: <code className="bg-gray-100 px-1 rounded">sku</code>,
          <code className="bg-gray-100 px-1 rounded ml-1">table_price</code> |
          Opcionais: description, ncm, season
        </p>
        {importMsg && (
          <p className={`text-sm mt-2 ${importMsg.startsWith('Erro') ? 'text-red-600' : 'text-green-700'}`}>
            {importMsg}
          </p>
        )}
      </div>

      {/* Filters */}
      <div className="card mb-4 flex flex-wrap gap-3 items-center">
        <select
          value={selectedCollection}
          onChange={e => setSelectedCollection(e.target.value)}
          className="border border-gray-300 rounded px-2 py-1.5 text-sm focus:outline-none focus:ring-1 focus:ring-hering-red"
        >
          <option value="">Selecione a coleção</option>
          {collections?.map(c => <option key={c} value={c}>{c}</option>)}
        </select>
        <input
          value={skuFilter}
          onChange={e => setSkuFilter(e.target.value)}
          placeholder="Buscar por SKU"
          className="border border-gray-300 rounded px-2 py-1.5 text-sm focus:outline-none focus:ring-1 focus:ring-hering-red"
        />
        <span className="text-sm text-gray-500">{prices?.length ?? 0} item(s)</span>
      </div>

      {/* Table */}
      {(selectedCollection || skuFilter) && (
        <div className="card overflow-hidden p-0">
          {isLoading ? (
            <div className="text-center py-8 text-gray-400">Carregando...</div>
          ) : !prices?.length ? (
            <div className="text-center py-8 text-gray-400">Nenhum produto encontrado</div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="bg-gray-50 border-b border-gray-100">
                  <tr>
                    <th className="text-left px-4 py-3 font-medium text-gray-600">SKU</th>
                    <th className="text-left px-4 py-3 font-medium text-gray-600">Descrição</th>
                    <th className="text-left px-4 py-3 font-medium text-gray-600">NCM</th>
                    <th className="text-right px-4 py-3 font-medium text-gray-600">Preço Tabela</th>
                    <th className="text-right px-4 py-3 font-medium text-gray-600">Preço Esperado*</th>
                  </tr>
                </thead>
                <tbody>
                  {prices.map(item => {
                    // Cálculo rápido com desconto padrão para exibição
                    const dc = discountConfigs?.[0]
                    const expected = dc
                      ? item.table_price * (1-dc.desconto_pex/100) * (1-dc.desconto_sell_in/100) * (1-dc.desconto_lucro_real/100)
                      : null
                    return (
                      <tr key={item.id} className="border-b border-gray-50 hover:bg-gray-50">
                        <td className="px-4 py-2.5 font-mono text-gray-700">{item.sku}</td>
                        <td className="px-4 py-2.5 text-gray-600">{item.description || '—'}</td>
                        <td className="px-4 py-2.5 text-gray-500 font-mono text-xs">{item.ncm || '—'}</td>
                        <td className="px-4 py-2.5 text-right font-medium">{fmtMoney(item.table_price)}</td>
                        <td className="px-4 py-2.5 text-right font-medium text-green-700">
                          {expected ? fmtMoney(expected) : '—'}
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
              <p className="text-xs text-gray-400 px-4 py-2">
                * Preço esperado calculado com os descontos do grupo padrão
              </p>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
