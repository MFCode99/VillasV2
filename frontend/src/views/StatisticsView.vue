<script setup>
import { computed, nextTick, onMounted, reactive, ref, watch } from 'vue'
import { api, errorMessage } from '../services/api'
import { useFeedbackStore } from '../stores/feedback'
import { displayRef } from '../utils/reference'
import { niceScale } from '../utils/chart'

const feedback = useFeedbackStore()
const now = new Date()
const filters = reactive({ year: now.getFullYear(), month: now.getMonth() + 1, catalog: 'all' })
const scope = ref('month')
const data = ref(null)
const catalogs = ref([])
const loading = ref(false)
const orderQ = ref('')
const orderStatus = ref('all')
const detailsTab = ref('products')
const orderLimit = ref(10)
const ordersCard = ref(null)
const focusedKey = ref(null)
let initialized = false

const money = value => new Intl.NumberFormat('pt-PT', { style: 'currency', currency: 'EUR', useGrouping: 'always' }).format(Number(value || 0))
const number = value => new Intl.NumberFormat('pt-PT', { useGrouping: 'always' }).format(Number(value || 0))
const percent = value => `${new Intl.NumberFormat('pt-PT', { maximumFractionDigits: 1 }).format(Math.abs(value))}%`
const plural = (value, one, many) => `${number(value)} ${Number(value) === 1 ? one : many}`
const compactMoney = value => {
  const amount = Number(value || 0)
  return amount >= 1000 ? `${new Intl.NumberFormat('pt-PT', { maximumFractionDigits: amount < 10000 ? 1 : 0 }).format(amount / 1000)} mil €` : `${Math.round(amount)} €`
}
const monthName = month => new Date(2024, Number(month) - 1, 1).toLocaleDateString('pt-PT', { month: 'short' }).replace('.', '')
const dayOf = value => value ? new Date(value).getDate() : '—'
const monthOf = value => value ? monthName(new Date(value).getMonth() + 1) : ''
const capitalize = value => value ? value.charAt(0).toUpperCase() + value.slice(1) : ''
const periodLabel = (year, month, style = 'long') => capitalize(new Date(year, Number(month) - 1, 1).toLocaleDateString('pt-PT', { month: style, year: 'numeric' }))
const selectedLabel = computed(() => scope.value === 'year' ? `Ano ${filters.year}` : periodLabel(filters.year, filters.month))
const selectedPeriod = computed({
  get: () => `${filters.year}-${String(filters.month).padStart(2, '0')}`,
  set: value => { const [year, month] = String(value).split('-').map(Number); filters.year = year; filters.month = month },
})
const periodOptions = computed(() => {
  const options = Array.from({ length: 24 }, (_, index) => {
    const value = new Date(now.getFullYear(), now.getMonth() - index, 1)
    return { title: periodLabel(value.getFullYear(), value.getMonth() + 1), value: `${value.getFullYear()}-${String(value.getMonth() + 1).padStart(2, '0')}` }
  })
  if (!options.some(item => item.value === selectedPeriod.value)) options.push({ title: periodLabel(filters.year, filters.month), value: selectedPeriod.value })
  return options
})
const yearOptions = computed(() => Array.from({ length: 8 }, (_, index) => now.getFullYear() - index))
const catalogLabel = item => item.slug === 'interpilhas' ? 'Utilidades' : item.label
const catalogOptions = computed(() => [{ title: 'Todos', value: 'all' }, ...catalogs.value.map(item => ({ title: item.active ? catalogLabel(item) : `${catalogLabel(item)} (desativado)`, value: item.slug }))])
const exportUrl = computed(() => `/admin/estatisticas/export.xlsx?scope=${scope.value}&year=${filters.year}&month=${filters.month}${filters.catalog === 'all' ? '' : `&catalog=${filters.catalog}`}`)
const isCurrentPeriod = computed(() => scope.value === 'year' ? filters.year >= now.getFullYear() : filters.year === now.getFullYear() && filters.month === now.getMonth() + 1)
const visibleSeries = computed(() => (data.value?.series || []).slice(-12))
const seriesMax = computed(() => Math.max(1, ...visibleSeries.value.map(row => Number(row.confirmed_revenue || 0))))
const chartRows = computed(() => scope.value === 'year' ? (data.value?.detail?.months || []) : (data.value?.detail?.daily || []))
const chartScale = computed(() => niceScale(Math.max(0, ...chartRows.value.map(row => Number(row.revenue || 0)))))
const chartMax = computed(() => chartScale.value.max)
const chartTicks = computed(() => chartScale.value.ticks)
const rowKey = row => row ? row.month ?? row.day : null
const bestRow = computed(() => chartRows.value.reduce((best, row) => Number(row.revenue) > Number(best?.revenue || 0) ? row : best, null))
const focusedRow = computed(() => bestRow.value ? chartRows.value.find(row => rowKey(row) === focusedKey.value) || bestRow.value : null)
const isBestRow = computed(() => rowKey(focusedRow.value) === rowKey(bestRow.value))
const rowLabel = row => scope.value === 'year' ? periodLabel(filters.year, row.month).replace(` de ${filters.year}`, '') : `${row.day} de ${periodLabel(filters.year, filters.month).split(' ')[0].toLowerCase()}`
const axisLabel = row => scope.value === 'year' ? monthName(row.month) : row.day === 1 || row.day % 5 === 0 ? row.day : ''
const previousMonth = computed(() => {
  const rows = data.value?.series || []
  const index = rows.findIndex(row => Number(row.year) === Number(filters.year) && Number(row.month) === Number(filters.month))
  return index > 0 ? rows[index - 1] : null
})
const revenueDelta = computed(() => {
  if (!data.value) return null
  const current = Number(data.value.detail.confirmed_revenue || 0)
  if (scope.value === 'year') {
    const previous = (data.value?.series || []).filter(row => Number(row.year) === filters.year - 1).reduce((sum, row) => sum + Number(row.confirmed_revenue || 0), 0)
    if (!previous) return current ? 100 : 0
    return ((current - previous) / previous) * 100
  }
  if (!previousMonth.value || !data.value) return null
  const previous = Number(previousMonth.value.confirmed_revenue || 0)
  if (!previous) return current ? 100 : 0
  return ((current - previous) / previous) * 100
})
const statusRow = status => (data.value?.detail?.status_breakdown || []).find(item => item.status === status) || { orders: 0, value: 0 }
const pending = computed(() => statusRow('pending'))
const statusOptions = computed(() => [
  { title: 'Todas', value: 'all', count: data.value?.detail?.orders_total || 0 },
  { title: 'Pendentes', value: 'pending', count: statusRow('pending').orders },
  { title: 'Confirmadas', value: 'confirmed', count: statusRow('confirmed').orders },
  { title: 'Enviadas', value: 'shipped', count: statusRow('shipped').orders },
])
const rankingTabs = [{ title: 'Produtos', value: 'products' }, { title: 'Clientes', value: 'customers' }, { title: 'Catálogos', value: 'catalogs' }]
const ranking = computed(() => {
  if (!data.value) return []
  const { insights, detail } = data.value
  const rows = detailsTab.value === 'products'
    ? insights.top_products.map(item => ({ key: item.ref, title: item.name, subtitle: `Ref. ${displayRef(item.ref)}, ${money(item.revenue)}`, value: Number(item.units), units: true }))
    : detailsTab.value === 'customers'
      ? insights.top_customers.map(item => ({ key: item.id, title: item.company || item.name, subtitle: plural(item.orders, 'encomenda', 'encomendas'), value: Number(item.revenue) }))
      : detail.catalog_breakdown.map(item => ({ key: item.slug, title: item.active ? catalogLabel(item) : `${catalogLabel(item)} (desativado)`, subtitle: `${plural(item.orders, 'encomenda', 'encomendas')}, ${plural(item.units, 'unidade', 'unidades')}`, value: Number(item.revenue) }))
  return rows.filter(row => row.value > 0)
})
const rankingMax = computed(() => Math.max(1, ...ranking.value.map(row => row.value)))
const shownOrders = computed(() => filteredOrders.value.slice(0, orderLimit.value))
const filteredOrders = computed(() => (data.value?.detail?.orders || []).filter(order => {
  const matchesStatus = orderStatus.value === 'all' || order.orderStatus === orderStatus.value
  const haystack = `${order.publicNumber} ${order.customerName} ${order.customerCompany} ${order.customerNif} ${order.catalogLabel}`.toLowerCase()
  return matchesStatus && (!orderQ.value || haystack.includes(orderQ.value.toLowerCase()))
}))

function statusIcon(status) { return { pending: 'mdi-clock-outline', confirmed: 'mdi-check-circle-outline', shipped: 'mdi-truck-delivery-outline' }[status] || 'mdi-circle-medium' }
function statusLabel(status) { return { pending: 'Pendente', confirmed: 'Confirmada', shipped: 'Enviada' }[status] || status }
async function showOrders(status) {
  orderQ.value = ''
  orderStatus.value = status
  await nextTick()
  ordersCard.value?.$el?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}
function shiftPeriod(amount) {
  if (scope.value === 'year') { filters.year += amount; return }
  const value = new Date(filters.year, filters.month - 1 + amount, 1)
  filters.year = value.getFullYear(); filters.month = value.getMonth() + 1
}
function selectMonth(row) { scope.value = 'month'; filters.year = Number(row.year); filters.month = Number(row.month) }
function selectAnnualMonth(row) { scope.value = 'month'; filters.month = Number(row.month) }
function resetPeriod() { filters.year = now.getFullYear(); filters.month = now.getMonth() + 1 }
async function load() {
  loading.value = true
  try {
    const params = { scope: scope.value, year: filters.year, month: filters.month }
    if (filters.catalog !== 'all') params.catalog = filters.catalog
    data.value = (await api.get('/admin/statistics', { params })).data
  } catch (error) { feedback.show(errorMessage(error), 'error') }
  finally { loading.value = false }
}
watch([orderQ, orderStatus], () => { orderLimit.value = 10 })
watch(() => [scope.value, filters.year, filters.month, filters.catalog], () => { focusedKey.value = null; orderLimit.value = 10; if (initialized) load() })
onMounted(async () => {
  try { catalogs.value = (await api.get('/admin/catalogs')).data.catalogs || [] }
  catch (error) { feedback.show(errorMessage(error), 'error') }
  initialized = true
  await load()
})
</script>

<template>
  <div class="page billing-page">
    <header class="billing-head">
      <h1>Faturação</h1>
      <v-btn :href="exportUrl" variant="tonal" color="primary" size="large" prepend-icon="mdi-microsoft-excel">Exportar {{ scope === 'year' ? 'ano' : 'mês' }}</v-btn>
    </header>

    <div class="billing-filters">
      <div class="seg" role="group" aria-label="Período da faturação">
        <button type="button" :aria-pressed="scope === 'month'" @click="scope = 'month'">Mês</button>
        <button type="button" :aria-pressed="scope === 'year'" @click="scope = 'year'">Ano</button>
      </div>
      <div class="period-nav">
        <v-btn icon="mdi-chevron-left" variant="text" color="primary" :aria-label="scope === 'year' ? 'Ano anterior' : 'Mês anterior'" @click="shiftPeriod(-1)" />
        <v-select v-if="scope === 'month'" v-model="selectedPeriod" :items="periodOptions" aria-label="Mês de faturação" hide-details class="period-select" />
        <v-select v-else v-model="filters.year" :items="yearOptions" aria-label="Ano de faturação" hide-details class="period-select" />
        <v-btn icon="mdi-chevron-right" variant="text" color="primary" :aria-label="scope === 'year' ? 'Ano seguinte' : 'Mês seguinte'" :disabled="isCurrentPeriod" @click="shiftPeriod(1)" />
      </div>
      <v-btn v-if="!isCurrentPeriod" variant="text" color="primary" @click="resetPeriod">Voltar a hoje</v-btn>
      <div v-if="catalogOptions.length > 2" class="pills" role="group" aria-label="Catálogo">
        <button v-for="item in catalogOptions" :key="item.value" type="button" :aria-pressed="filters.catalog === item.value" @click="filters.catalog = item.value">{{ item.title }}</button>
      </div>
    </div>

    <v-skeleton-loader v-if="loading && !data" type="article, article, table" />
    <div v-else-if="data" class="billing-body" :class="{ 'is-loading': loading }" :aria-busy="loading">
      <div class="billing-grid">
        <v-card class="soft-card hero">
          <div class="hero-top">
            <div>
              <div class="hero-label">Faturação confirmada em {{ scope === 'year' ? filters.year : selectedLabel.toLowerCase() }}</div>
              <div class="hero-value">{{ money(data.detail.confirmed_revenue) }}</div>
              <div v-if="revenueDelta !== null" class="hero-delta" :class="revenueDelta >= 0 ? 'is-up' : 'is-down'"><v-icon size="20">{{ revenueDelta >= 0 ? 'mdi-trending-up' : 'mdi-trending-down' }}</v-icon>{{ percent(revenueDelta) }} face ao {{ scope === 'year' ? 'ano' : 'mês' }} anterior</div>
              <div v-else class="hero-delta">Sem período anterior para comparar</div>
            </div>
            <div v-if="focusedRow" class="readout" aria-live="polite">
              <span>{{ rowLabel(focusedRow) }}<template v-if="isBestRow">, o melhor {{ scope === 'year' ? 'mês' : 'dia' }}</template></span>
              <strong>{{ money(focusedRow.revenue) }}</strong>
              <span>{{ plural(focusedRow.orders, 'encomenda', 'encomendas') }}</span>
              <button v-if="scope === 'year'" type="button" class="link-button" @click="selectAnnualMonth(focusedRow)">Abrir mês</button>
            </div>
          </div>

          <div v-if="focusedRow" class="chart" role="group" :aria-label="`Faturação de ${selectedLabel}. Toque numa barra para ver o valor.`">
            <div class="chart-grid" aria-hidden="true"><div v-for="tick in chartTicks" :key="tick" :style="{ bottom: `${tick / chartMax * 100}%` }"><span>{{ compactMoney(tick) }}</span></div></div>
            <div class="chart-bars" :class="{ annual: scope === 'year' }">
              <button v-for="row in chartRows" :key="rowKey(row)" type="button" class="bar" :class="{ active: rowKey(row) === rowKey(focusedRow) }" :aria-pressed="rowKey(row) === rowKey(focusedRow)" :aria-label="`${rowLabel(row)}: ${money(row.revenue)}, ${plural(row.orders, 'encomenda', 'encomendas')}`" @click="focusedKey = rowKey(row)" @pointerenter="event => { if (event.pointerType === 'mouse') focusedKey = rowKey(row) }" @focus="focusedKey = rowKey(row)">
                <i :style="{ height: `${Number(row.revenue) ? Math.max(2, Number(row.revenue) / chartMax * 100) : 0}%` }" />
              </button>
            </div>
            <div class="chart-axis" :class="{ annual: scope === 'year' }" aria-hidden="true"><span v-for="row in chartRows" :key="rowKey(row)" :class="{ active: rowKey(row) === rowKey(focusedRow) }">{{ axisLabel(row) }}</span></div>
          </div>
          <div v-else class="empty-state">Ainda não há encomendas confirmadas neste período.</div>
        </v-card>

        <div class="side">
          <button type="button" class="pending-card" :disabled="!pending.orders" @click="showOrders('pending')">
            <span class="pending-text"><span>Por confirmar</span><strong>{{ money(pending.value) }}</strong><span>{{ pending.orders ? plural(pending.orders, 'encomenda à espera', 'encomendas à espera') : 'Está tudo em dia' }}</span></span>
            <v-icon v-if="pending.orders" size="26">mdi-chevron-right</v-icon>
          </button>
          <v-card class="soft-card facts">
            <dl>
              <div><dt>Confirmadas</dt><dd>{{ number(data.detail.confirmed_orders) }}</dd></div>
              <div><dt>Valor médio</dt><dd>{{ money(data.detail.average_order_value) }}</dd></div>
              <div><dt>Clientes que compraram</dt><dd>{{ number(data.detail.unique_customers) }}</dd></div>
              <div><dt>Unidades</dt><dd>{{ number(data.detail.confirmed_units) }}</dd></div>
            </dl>
          </v-card>
        </div>
      </div>

      <v-card v-if="scope === 'month'" class="soft-card block">
        <h2>Últimos 12 meses</h2>
        <div class="month-grid">
          <button v-for="row in visibleSeries" :key="`${row.year}-${row.month}`" type="button" class="month" :aria-pressed="row.year === filters.year && row.month === filters.month" :aria-label="`${periodLabel(row.year, row.month)}: ${money(row.confirmed_revenue)}`" @click="selectMonth(row)">
            <span class="month-track"><i :style="{ height: `${Number(row.confirmed_revenue) ? Math.max(4, Number(row.confirmed_revenue) / seriesMax * 100) : 0}%` }" /></span>
            <b>{{ monthName(row.month) }}</b>
            <span>{{ compactMoney(row.confirmed_revenue) }}</span>
          </button>
        </div>
      </v-card>

      <v-card class="soft-card block">
        <div class="block-head">
          <h2>Mais vendidos</h2>
          <div class="seg" role="group" aria-label="Ver por">
            <button v-for="tab in rankingTabs" :key="tab.value" type="button" :aria-pressed="detailsTab === tab.value" @click="detailsTab = tab.value">{{ tab.title }}</button>
          </div>
        </div>
        <ol v-if="ranking.length" class="ranking">
          <li v-for="row in ranking" :key="row.key">
            <div class="ranking-text"><b>{{ row.title }}</b><span>{{ row.subtitle }}</span></div>
            <strong>{{ row.units ? `${number(row.value)} un.` : money(row.value) }}</strong>
            <span class="ranking-track" aria-hidden="true"><i :style="{ width: `${row.value / rankingMax * 100}%` }" /></span>
          </li>
        </ol>
        <div v-else class="empty-state">Sem vendas confirmadas neste período.</div>
      </v-card>

      <v-card ref="ordersCard" class="soft-card block orders">
        <div class="block-head">
          <h2>Encomendas</h2>
          <v-text-field v-model="orderQ" placeholder="Procurar cliente ou número" aria-label="Procurar encomendas" hide-details clearable prepend-inner-icon="mdi-magnify" class="orders-search" />
        </div>
        <div class="pills" role="group" aria-label="Estado">
          <button v-for="item in statusOptions" :key="item.value" type="button" :aria-pressed="orderStatus === item.value" @click="orderStatus = item.value">{{ item.title }} <span class="pill-count">{{ number(item.count) }}</span></button>
        </div>
        <ul v-if="filteredOrders.length" class="order-list">
          <li v-for="order in shownOrders" :key="order.id">
            <router-link :to="`/admin/encomendas/${order.publicNumber}`">
              <span class="order-date"><b>{{ dayOf(order.createdAt) }}</b>{{ monthOf(order.createdAt) }}</span>
              <span class="order-who"><b>{{ order.customerCompany || order.customerName }}</b><span>{{ order.publicNumber }}, {{ order.catalogLabel }}</span></span>
              <span class="order-status" :class="`is-${order.orderStatus}`"><v-icon size="18">{{ statusIcon(order.orderStatus) }}</v-icon>{{ statusLabel(order.orderStatus) }}</span>
              <span class="order-total"><b>{{ money(order.total) }}</b><span>{{ plural(order.units, 'unidade', 'unidades') }}</span></span>
              <v-icon class="order-go">mdi-chevron-right</v-icon>
            </router-link>
          </li>
        </ul>
        <div v-else class="empty-state">Nenhuma encomenda corresponde à procura.</div>
        <v-btn v-if="shownOrders.length < filteredOrders.length" block variant="tonal" color="primary" size="large" class="mt-3" @click="orderLimit += 20">Mostrar mais {{ Math.min(20, filteredOrders.length - shownOrders.length) }} de {{ filteredOrders.length - shownOrders.length }}</v-btn>
      </v-card>
    </div>
  </div>
</template>

<style scoped>
.billing-head { align-items: center; display: flex; gap: 16px; justify-content: space-between; margin-bottom: 20px; }
.billing-head h1 { font-size: clamp(1.8rem, 3vw, 2.3rem); font-weight: 700; letter-spacing: -.025em; line-height: 1.1; }
.billing-filters { align-items: center; display: flex; flex-wrap: wrap; gap: 14px 18px; margin-bottom: 22px; }
.billing-filters > .pills { flex: 1 1 100%; min-width: 0; }
@media (min-width: 1024px) { .billing-filters > .pills { flex: 1 1 320px; } }
.period-nav { align-items: center; display: flex; gap: 2px; }
.period-select { min-width: 220px; }
.billing-body { display: grid; gap: 18px; transition: opacity .18s ease; }
.billing-body.is-loading { opacity: .55; }
.billing-grid { display: grid; gap: 18px; grid-template-columns: minmax(0, 1fr) 320px; }
.hero { display: flex; flex-direction: column; gap: 26px; padding: 26px; }
.hero-top { align-items: flex-start; display: flex; gap: 20px; justify-content: space-between; }
.hero-label { color: rgba(var(--v-theme-on-surface), .72); font-weight: 550; }
.hero-value { font-size: clamp(2.3rem, 5vw, 3.3rem); font-weight: 700; letter-spacing: -.035em; line-height: 1.1; margin: 6px 0 8px; white-space: nowrap; }
.hero-delta { align-items: center; color: rgba(var(--v-theme-on-surface), .72); display: flex; font-weight: 600; gap: 6px; }
.hero-delta.is-up { color: rgb(var(--v-theme-success)); }
.hero-delta.is-down { color: rgb(var(--v-theme-error)); }
.readout { background: rgba(var(--v-theme-primary), .07); border-radius: 14px; display: grid; flex: 0 0 auto; gap: 1px; min-width: 200px; padding: 12px 16px; }
.readout span { color: rgba(var(--v-theme-on-surface), .74); font-size: .9rem; }
.readout strong { font-size: 1.25rem; font-variant-numeric: tabular-nums; }
.link-button { background: transparent; border: 0; color: rgb(var(--v-theme-primary)); cursor: pointer; font: inherit; font-weight: 650; min-height: 40px; padding: 0; text-align: left; text-decoration: underline; text-underline-offset: 3px; }
.chart { margin-top: auto; padding-left: 56px; position: relative; }
.chart-grid { height: 220px; inset: 0 0 auto 56px; pointer-events: none; position: absolute; }
.chart-grid > div { border-top: 1px solid rgba(var(--v-theme-on-surface), .1); left: 0; position: absolute; right: 0; }
.chart-grid span { color: rgba(var(--v-theme-on-surface), .68); font-size: .8rem; font-variant-numeric: tabular-nums; position: absolute; right: calc(100% + 10px); top: -9px; white-space: nowrap; }
.chart-bars, .chart-axis { display: grid; grid-auto-columns: minmax(0, 1fr); grid-auto-flow: column; }
.chart-bars { height: 220px; position: relative; }
.bar { align-items: flex-end; background: transparent; border: 0; border-radius: 6px 6px 0 0; cursor: pointer; display: flex; height: 100%; justify-content: center; padding: 0 2px; }
.bar i { background: color-mix(in srgb, rgb(var(--v-theme-primary)) 58%, rgb(var(--v-theme-surface))); border-radius: 4px 4px 0 0; display: block; max-width: 30px; transition: height .45s cubic-bezier(.2, .8, .2, 1), background-color .18s ease; width: 100%; }
.annual .bar i { max-width: 44px; }
.bar.active { background: rgba(var(--v-theme-primary), .08); }
.bar.active i { background: rgb(var(--v-theme-primary)); }
.bar:focus-visible { outline: 2px solid rgb(var(--v-theme-primary)); outline-offset: 1px; }
.chart-axis { color: rgba(var(--v-theme-on-surface), .7); font-size: .82rem; font-variant-numeric: tabular-nums; margin-top: 8px; }
.chart-axis span { display: flex; justify-content: center; overflow: visible; white-space: nowrap; width: 100%; }
.chart-axis .active { color: rgb(var(--v-theme-primary)); font-weight: 700; }
.side { display: flex; flex-direction: column; gap: 18px; }
.pending-card { align-items: center; background: color-mix(in srgb, rgb(var(--v-theme-secondary)) 12%, rgb(var(--v-theme-surface))); border: 1px solid color-mix(in srgb, rgb(var(--v-theme-secondary)) 34%, transparent); border-radius: var(--site-card-radius); color: rgb(var(--v-theme-on-surface)); cursor: pointer; display: flex; font: inherit; justify-content: space-between; min-height: 116px; padding: 20px 18px 20px 22px; text-align: left; }
.pending-card:disabled { cursor: default; }
.pending-card:focus-visible { outline: 3px solid rgba(var(--v-theme-secondary), .5); outline-offset: 2px; }
.pending-text { display: grid; gap: 2px; }
.pending-text strong { font-size: 1.6rem; letter-spacing: -.02em; line-height: 1.25; }
.facts { flex: 1; padding: 8px 22px; }
.facts dl { display: flex; flex-direction: column; height: 100%; }
.facts dl > div { align-items: center; display: flex; flex: 1; gap: 14px; justify-content: space-between; min-height: 58px; }
.facts dl > div + div { border-top: 1px solid rgba(var(--v-theme-on-surface), .1); }
.facts dt { color: rgba(var(--v-theme-on-surface), .74); }
.facts dd { font-size: 1.15rem; font-variant-numeric: tabular-nums; font-weight: 700; margin: 0; white-space: nowrap; }
.block { padding: 24px 26px; }
.block h2 { font-size: 1.3rem; font-weight: 700; letter-spacing: -.015em; }
.block-head { align-items: center; display: flex; flex-wrap: wrap; gap: 12px 20px; justify-content: space-between; margin-bottom: 16px; }
.month-grid { display: grid; gap: 6px; grid-template-columns: repeat(12, minmax(0, 1fr)); margin-top: 16px; }
.month { background: transparent; border: 0; border-radius: 12px; color: inherit; cursor: pointer; display: grid; font: inherit; gap: 2px; justify-items: center; padding: 10px 2px; transition: background-color .18s ease; }
.month-track { align-items: flex-end; display: flex; height: 84px; justify-content: center; margin-bottom: 6px; width: 100%; }
.month-track i { background: color-mix(in srgb, rgb(var(--v-theme-primary)) 58%, rgb(var(--v-theme-surface))); border-radius: 4px 4px 0 0; display: block; transition: height .45s cubic-bezier(.2, .8, .2, 1); width: min(32px, 70%); }
.month > span:last-child { color: rgba(var(--v-theme-on-surface), .72); font-size: .82rem; font-variant-numeric: tabular-nums; white-space: nowrap; }
.month[aria-pressed="true"] { background: rgba(var(--v-theme-primary), .1); }
.month[aria-pressed="true"] i { background: rgb(var(--v-theme-primary)); }
.month:focus-visible { outline: 3px solid rgba(var(--v-theme-primary), .4); }
.ranking { column-gap: 40px; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); list-style: none; padding: 0; }
.ranking li { align-items: center; display: grid; gap: 8px 16px; grid-template-columns: minmax(0, 1fr) auto; padding: 12px 0; }
.ranking-text { display: grid; min-width: 0; }
.ranking-text b { font-weight: 650; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.ranking-text span { color: rgba(var(--v-theme-on-surface), .7); font-size: .9rem; }
.ranking strong { font-variant-numeric: tabular-nums; white-space: nowrap; }
.ranking-track { background: rgba(var(--v-theme-on-surface), .08); border-radius: 3px; grid-column: 1 / -1; height: 6px; overflow: hidden; }
.ranking-track i { background: rgb(var(--v-theme-primary)); border-radius: 3px; display: block; height: 100%; transition: width .45s cubic-bezier(.2, .8, .2, 1); }
.orders { scroll-margin-top: 84px; }
.orders-search { flex: 0 1 340px; min-width: 240px; }
.pill-count { font-variant-numeric: tabular-nums; margin-left: 4px; opacity: .72; }
.order-list { list-style: none; margin-top: 14px; padding: 0; }
.order-list li + li { border-top: 1px solid rgba(var(--v-theme-on-surface), .09); }
.order-list a { align-items: center; border-radius: 12px; color: inherit; display: grid; gap: 18px; grid-template-columns: 48px minmax(0, 1fr) 132px minmax(118px, auto) 24px; min-height: 72px; padding: 10px 6px; text-decoration: none; }
.order-list a:focus-visible { outline: 3px solid rgba(var(--v-theme-primary), .4); }
.order-list a > span > span { color: rgba(var(--v-theme-on-surface), .7); font-size: .9rem; }
.order-date { color: rgba(var(--v-theme-on-surface), .7); display: grid; font-size: .85rem; justify-items: center; line-height: 1.2; }
.order-date b { color: rgb(var(--v-theme-on-surface)); font-size: 1.25rem; font-variant-numeric: tabular-nums; }
.order-who { display: grid; min-width: 0; }
.order-who > * { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.order-status { align-items: center; display: inline-flex; font-weight: 600; gap: 7px; }
.order-status.is-pending .v-icon { color: rgb(var(--v-theme-warning)); }
.order-status.is-confirmed .v-icon { color: rgb(var(--v-theme-success)); }
.order-status.is-shipped .v-icon { color: rgb(var(--v-theme-info)); }
.order-total { display: grid; font-variant-numeric: tabular-nums; justify-items: end; white-space: nowrap; }
.order-go { opacity: .5; }
@media (hover: hover) { .month:hover, .order-list a:hover { background: rgba(var(--v-theme-primary), .05); } }
@media (max-width: 1023px) {
  .billing-grid { grid-template-columns: minmax(0, 1fr); }
  .side { flex-direction: row; }
  .side > * { flex: 1 1 0; }
  .facts dl { display: grid; gap: 0 22px; grid-template-columns: 1fr 1fr; }
  .facts dl > div { align-items: flex-start; flex-direction: column; gap: 0; justify-content: center; }
  .facts dl > div:nth-child(2) { border-top: 0; }
  .facts { flex-grow: 1.5; }
}
@media (max-width: 700px) {
  .hero-top, .side { flex-direction: column; }
  .readout { width: 100%; }
  .hero, .block { padding: 20px 16px; }
  .chart { padding-left: 46px; }
  .chart-grid { left: 46px; }
  .bar { padding-inline: 1px; }
  .month-grid { grid-template-columns: repeat(6, minmax(0, 1fr)); }
  .ranking { grid-template-columns: minmax(0, 1fr); }
  .period-nav { flex: 1 1 100%; }
  .period-select { flex: 1; min-width: 0; }
  .orders-search { flex: 1 1 100%; }
  .order-list a { gap: 10px; grid-template-columns: 40px minmax(0, 1fr) auto; }
  .order-status { font-size: .9rem; grid-column: 2; grid-row: 2; }
  .order-total { grid-column: 3; grid-row: 1; }
  .order-go { display: none; }
}
</style>
