export type UserRole = 'admin' | 'store'

export interface User {
  id: number
  name: string
  email: string
  role: UserRole
  cnpj?: string
  is_active: boolean
  created_at: string
}

export interface AuthToken {
  access_token: string
  token_type: string
  user: User
}

export interface Store {
  id: number
  name: string
  cnpj: string
  manager_emails: string[]
  group_name?: string
  is_active: boolean
  created_at: string
}

export interface InvoiceItem {
  id: number
  numero_item: number
  sku: string
  descricao?: string
  quantidade: number
  unidade?: string
  preco_unitario_nf: number
  valor_total_item: number
  desconto_item: number
  preco_tabela?: number
  preco_esperado?: number
  divergencia_unitaria?: number
  divergencia_total?: number
  tem_divergencia: boolean
}

export type InvoiceStatus = 'pending' | 'ok' | 'divergence' | 'ignored'

export interface Invoice {
  id: number
  chave_acesso: string
  numero_nf: string
  serie?: string
  emitente_cnpj: string
  emitente_nome?: string
  destinatario_cnpj: string
  destinatario_nome?: string
  data_emissao: string
  valor_total_produtos: number
  valor_total_nf: number
  parcelas: Array<{ numero: string; vencimento: string; valor: number }>
  data_ultimo_vencimento?: string
  prazo_dias_calculado?: number
  status: InvoiceStatus
  tem_divergencia_preco: boolean
  tem_divergencia_prazo: boolean
  prazo_esperado_dias?: number
  observacoes?: string
  colecao?: string
  created_at: string
  items: InvoiceItem[]
}

export interface InvoiceSummary {
  id: number
  numero_nf: string
  destinatario_cnpj: string
  destinatario_nome?: string
  data_emissao: string
  valor_total_nf: number
  data_ultimo_vencimento?: string
  status: InvoiceStatus
  tem_divergencia_preco: boolean
  tem_divergencia_prazo: boolean
}

export interface InvoiceStats {
  total: number
  divergencias_preco: number
  divergencias_prazo: number
  pendentes: number
  valor_total_divergencia: number
}

export interface PriceTableItem {
  id: number
  sku: string
  description?: string
  ncm?: string
  collection?: string
  season?: string
  table_price: number
  is_active: boolean
  created_at: string
}

export interface DiscountConfig {
  id: number
  name: string
  group_name: string
  desconto_pex: number
  desconto_sell_in: number
  desconto_lucro_real: number
  prazo_base_dias: number
  prazo_bonus_sell_in_dias: number
  indexador_financeiro: number
  tolerancia_preco: number
  is_active: boolean
  created_at: string
}
