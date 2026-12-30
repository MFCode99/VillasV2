<script setup>
import { computed, nextTick, onMounted, reactive, ref, watch } from 'vue'
import { api, errorMessage } from '../services/api'
import { useFeedbackStore } from '../stores/feedback'
import { displayRef } from '../utils/reference'
import { useCountUp } from '../utils/countUp'
import BillingChart from '../components/BillingChart.vue'
import TrendDelta from '../components/TrendDelta.vue'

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
let initialized = false
let lastRequest = 0

const money = value => new Intl.NumberFormat('pt-PT', { style: 'currency', currency: 'EUR', useGrouping: 'always' }).format(Number(value || 0))
const number = value => new Intl.NumberFormat('pt-PT', { useGrouping: 'always' }).format(Number(value || 0))
const share = (value, total) => Number(total) ? Number(value) / Number(total) * 100 : 0
const shareText = value => value > 0 && value < 1 ? 'menos de 1%' : `${Math.round(value)}%`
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
const loadedLabel = computed(() => data.value.scope === 'year' ? String(data.value.report.year) : periodLabel(data.value.report.year, data.value.report.month).toLowerCase())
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
const trends = computed(() => data.value.trends)
const chartRows = computed(() => (data.value.scope === 'year' ? data.value.detail.months : data.value.detail.daily).map(row => {
  const key = row.month ?? row.day
  const monthly = data.value.scope === 'year'
  return {
    ...row, key,
    label: monthly ? periodLabel(data.value.report.year, key).toLowerCase() : `${key} de ${longMonth(data.value.report.month)}`,
    axis: monthly ? monthName(key) : key === 1 || key % 5 === 0 ? key : '',
  }
}))
const longMonth = month => new Date(2024, Number(month) - 1, 1).toLocaleDateString('pt-PT', { month: 'long' })
const previousName = computed(() => {
  const { year, month } = trends.value.previous
  return month ? `${longMonth(month)}${year === data.value.report.year ? '' : ` de ${year}`}` : String(year)
})
const formats = { revenue: money, orders: value => plural(value, 'encomenda', 'encomendas'), units: value => plural(value, 'unidade', 'unidades'), compactMoney, number }
const comparisons = computed(() => {
  const { previous, year_ago: yearAgo, in_progress: running, projection } = trends.value
  const until = running ? ', até à mesma altura' : ''
  const rows = [{ key: 'previous', label: `${capitalize(previousName.value)}${until}`, value: previous.revenue, compare: true }]
  if (yearAgo && Number(yearAgo.revenue)) rows.push({ key: 'year', label: `${capitalize(longMonth(data.value.report.month))} de ${data.value.report.year - 1}${until}`, value: yearAgo.revenue, compare: true })
  if (projection) rows.push({ key: 'projection', label: `Se mantiver o ritmo, o ${data.value.scope === 'year' ? 'ano' : 'mês'} fecha em`, value: projection })
  return rows
})
const facts = computed(() => {
  const { current, previous } = trends.value
  return [
    { label: 'Confirmadas', text: number(current.orders), now: current.orders, before: previous.orders },
    { label: 'Valor médio', text: money(current.average), now: current.average, before: previous.average },
    { label: 'Clientes', text: number(current.customers), now: current.customers, before: previous.customers },
    { label: 'Unidades', text: number(current.units), now: current.units, before: previous.units },
  ]
})
const shownRevenue = useCountUp(() => data.value?.detail?.confirmed_revenue)
const weekdayNames = ['segunda', 'terça', 'quarta', 'quinta', 'sexta', 'sábado', 'domingo']
const weekdayMax = computed(() => Math.max(1, ...trends.value.weekdays.map(row => Number(row.revenue))))
const bestWeekday = computed(() => trends.value.weekdays.reduce((best, row) => Number(row.revenue) > Number(best?.revenue || 0) ? row : best, null))
const customerGroups = computed(() => [
  { key: 'returning', title: 'Já compravam', ...trends.value.customers.returning },
  { key: 'new', title: 'Primeira compra', ...trends.value.customers.new },
])
const waitText = computed(() => {
  const hours = trends.value.median_hours_to_confirm
  if (hours === null) return '—'
  if (hours < 1) return 'Menos de 1 hora'
  return hours < 48 ? plural(Math.round(hours), 'hora', 'horas') : plural(Math.round(hours / 24), 'dia', 'dias')
})
const statusRow = status => (data.value?.detail?.status_breakdown || []).find(item => item.status === status) || { orders: 0, value: 0 }
const pending = computed(() => statusRow('pending'))
const shownPending = useCountUp(() => pending.value.value)
const statusOptions = computed(() => [
  { title: 'Todas', value: 'all', count: data.value?.detail?.orders_total || 0 },
  { title: 'Pendentes', value: 'pending', count: statusRow('pending').orders },
  { title: 'Confirmadas', value: 'confirmed', count: statusRow('confirmed').orders },
  { title: 'Enviadas', value: 'shipped', count: statusRow('shipped').orders },
])
const statusFlow = computed(() => statusOptions.value.slice(1).map(item => ({ ...item, amount: Number(statusRow(item.value).value) })))
const statusTotal = computed(() => statusFlow.value.reduce((sum, item) => sum + item.amount, 0))
const rankingTabs = [{ title: 'Produtos', value: 'products' }, { title: 'Clientes', value: 'customers' }, { title: 'Categorias', value: 'categories' }, { title: 'Catálogos', value: 'catalogs' }]
const ranking = computed(() => {
  if (!data.value) return []
  const { insights, detail } = data.value
  const rows = detailsTab.value === 'products'
    ? insights.top_products.map(item => ({ key: item.ref, title: item.name, subtitle: `Ref. ${displayRef(item.ref)}, ${money(item.revenue)}`, value: Number(item.units), units: true, before: trends.value.previous_products[item.ref] }))
    : detailsTab.value === 'customers'
      ? insights.top_customers.map(item => ({ key: item.id, title: item.company || item.name, subtitle: plural(item.orders, 'encomenda', 'encomendas'), value: Number(item.revenue), before: trends.value.previous_customers[item.id], to: `/admin/utilizadores/${item.id}` }))
      : detailsTab.value === 'categories'
        ? trends.value.categories.map(item => ({ key: item.slug || 'none', title: item.label, subtitle: plural(item.units, 'unidade', 'unidades'), value: Number(item.revenue) }))
      : detail.catalog_breakdown.map(item => ({ key: item.slug, title: item.active ? catalogLabel(item) : `${catalogLabel(item)} (desativado)`, subtitle: `${plural(item.orders, 'encomenda', 'encomendas')}, ${plural(item.units, 'unidade', 'unidades')}`, value: Number(item.revenue) }))
  return rows.filter(row => row.value > 0).map(row => ({ ...row, share: share(row.value, row.units ? detail.confirmed_units : detail.confirmed_revenue) }))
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
function openMonth(month) { scope.value = 'month'; filters.month = Number(month) }
function resetPeriod() { filters.year = now.getFullYear(); filters.month = now.getMonth() + 1 }
async function load() {
  const request = ++lastRequest
  loading.value = true
  try {
    const params = { scope: scope.value, year: filters.year, month: filters.month }
    if (filters.catalog !== 'all') params.catalog = filters.catalog
    const result = (await api.get('/admin/statistics', { params })).data
    if (request === lastRequest) data.value = result
  } catch (error) { if (request === lastRequest) feedback.show(errorMessage(error), 'error') }
  finally { if (request === lastRequest) loading.value = false }
}
watch([orderQ, orderStatus], () => { orderLimit.value = 10 })
watch(() => [scope.value, filters.year, filters.month, filters.catalog], () => { orderLimit.value = 10; if (initialized) load() })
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
              <div class="hero-label">Faturação confirmada em {{ loadedLabel }}</div>
              <div class="hero-value">{{ money(shownRevenue) }}</div>
            </div>
            <dl class="compare">
              <div v-for="row in comparisons" :key="row.key">
                <dt>{{ row.label }}</dt>
                <dd>{{ money(row.value) }}<TrendDelta v-if="row.compare" :current="data.detail.confirmed_revenue" :previous="row.value" /></dd>
              </div>
            </dl>
          </div>
          <BillingChart v-if="trends.current.orders" :rows="chartRows" :previous="trends.previous.buckets" :current-key="trends.current_key" :annual="data.scope === 'year'" :current-name="capitalize(loadedLabel)" :previous-name="capitalize(previousName)" :formats="formats" @open="openMonth" />
          <div v-else class="empty-state">Ainda não há encomendas confirmadas neste período.</div>
        </v-card>

        <div class="side">
          <button type="button" class="pending-card" :disabled="!pending.orders" @click="showOrders('pending')">
            <span class="pending-text"><span>Por confirmar</span><strong>{{ money(shownPending) }}</strong><span>{{ pending.orders ? plural(pending.orders, 'encomenda à espera', 'encomendas à espera') : 'Está tudo em dia' }}</span></span>
            <v-icon v-if="pending.orders" size="26">mdi-chevron-right</v-icon>
          </button>
          <v-card class="soft-card facts">
            <dl>
              <div v-for="fact in facts" :key="fact.label"><dt>{{ fact.label }}</dt><dd>{{ fact.text }}<TrendDelta :current="fact.now" :previous="fact.before" /></dd></div>
            </dl>
          </v-card>
        </div>
      </div>

      <div v-if="trends.current.orders" class="insights">
        <v-card class="soft-card block">
          <h2>Quando compram</h2>
          <p v-if="bestWeekday">O dia mais forte é {{ weekdayNames[bestWeekday.weekday] }}, com {{ shareText(share(bestWeekday.revenue, data.detail.confirmed_revenue)) }} do valor.</p>
          <ul class="weekdays">
            <li v-for="row in trends.weekdays" :key="row.weekday" :class="{ best: row === bestWeekday }" :aria-label="`${weekdayNames[row.weekday]}: ${money(row.revenue)}, ${plural(row.orders, 'encomenda', 'encomendas')}`">
              <span class="weekday-value">{{ Number(row.revenue) ? compactMoney(row.revenue).replace(' €', Number(row.revenue) < 1000 ? ' €' : '') : '' }}</span>
              <span class="weekday-track"><i :style="{ height: `${Number(row.revenue) ? Math.max(3, Number(row.revenue) / weekdayMax * 100) : 0}%`, animationDelay: `${row.weekday * 50}ms` }" /></span>
              <b>{{ capitalize(weekdayNames[row.weekday].slice(0, 3)) }}</b>
            </li>
          </ul>
        </v-card>

        <v-card class="soft-card block">
          <h2>Quem compra</h2>
          <p>{{ plural(trends.current.customers, 'cliente comprou', 'clientes compraram') }} neste período.</p>
          <div class="split" aria-hidden="true"><i v-for="group in customerGroups.filter(item => Number(item.revenue))" :key="group.key" :class="`is-${group.key}`" :style="{ flexGrow: Number(group.revenue) }" /></div>
          <dl class="lines">
            <div v-for="group in customerGroups" :key="group.key"><dt :class="`has-key is-${group.key}`">{{ group.title }}<small>{{ plural(group.customers, 'cliente', 'clientes') }}, {{ shareText(share(group.revenue, data.detail.confirmed_revenue)) }}</small></dt><dd>{{ money(group.revenue) }}</dd></div>
            <div><dt>Compra média por cliente</dt><dd>{{ money(Number(trends.current.revenue) / Math.max(1, trends.current.customers)) }}</dd></div>
            <div><dt>Encomendas por cliente</dt><dd>{{ (trends.current.orders / Math.max(1, trends.current.customers)).toLocaleString('pt-PT', { maximumFractionDigits: 1 }) }}</dd></div>
          </dl>
        </v-card>

        <v-card class="soft-card block">
          <h2>Ritmo das encomendas</h2>
          <div class="split" aria-hidden="true"><i v-for="item in statusFlow.filter(row => row.amount)" :key="item.value" :class="`is-${item.value}`" :style="{ flexGrow: item.amount }" /></div>
          <div class="flow">
            <button v-for="item in statusFlow" :key="item.value" type="button" :disabled="!item.count" @click="showOrders(item.value)"><span class="has-key" :class="`is-${item.value}`">{{ item.title }}<small>{{ plural(item.count, 'encomenda', 'encomendas') }}, {{ shareText(share(item.amount, statusTotal)) }}</small></span><strong>{{ money(item.amount) }}</strong></button>
          </div>
          <dl class="lines">
            <div><dt>Tempo habitual até confirmar</dt><dd>{{ waitText }}</dd></div>
            <div v-if="trends.largest_order"><dt>Maior encomenda<small>{{ trends.largest_order.customer }}</small></dt><dd><router-link :to="`/admin/encomendas/${trends.largest_order.publicNumber}`">{{ money(trends.largest_order.total) }}</router-link></dd></div>
          </dl>
        </v-card>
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
        <ol v-if="ranking.length" :key="detailsTab" class="ranking">
          <li v-for="(row, index) in ranking" :key="row.key">
            <span class="ranking-place">{{ index + 1 }}</span>
            <div class="ranking-text"><router-link v-if="row.to" :to="row.to">{{ row.title }}</router-link><b v-else>{{ row.title }}</b><span>{{ row.subtitle }}</span></div>
            <div class="ranking-value"><strong>{{ row.units ? `${number(row.value)} un.` : money(row.value) }}</strong><span><TrendDelta :current="row.value" :previous="row.before" />{{ shareText(row.share) }}</span></div>
            <span class="ranking-track" aria-hidden="true"><i :style="{ width: `${row.value / rankingMax * 100}%`, animationDelay: `${index * 45}ms` }" /></span>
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
.hero-top { display: grid; gap: 14px; }
.hero-label { color: rgba(var(--v-theme-on-surface), .72); font-weight: 550; }
.hero-value { font-size: clamp(2.3rem, 5vw, 3.3rem); font-weight: 700; letter-spacing: -.035em; line-height: 1.1; margin: 6px 0 8px; white-space: nowrap; }
.compare { display: grid; gap: 14px 24px; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); margin: 0; }
.compare > div { border-top: 1px solid rgba(var(--v-theme-on-surface), .12); display: flex; flex-direction: column; gap: 4px; justify-content: space-between; padding-top: 12px; }
.compare dt { color: rgba(var(--v-theme-on-surface), .72); font-size: .9rem; }
.compare dd { align-items: center; display: flex; font-size: 1.1rem; font-variant-numeric: tabular-nums; font-weight: 650; gap: 10px; margin: 0; white-space: nowrap; }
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
.facts dd { align-items: center; display: flex; flex-wrap: wrap; gap: 0 10px; justify-content: flex-end; }
.block { padding: 24px 26px; }
.block h2 { margin: 0; font-size: 1.3rem; font-weight: 700; letter-spacing: -.015em; }
.block-head { align-items: center; display: flex; flex-wrap: wrap; gap: 12px 20px; justify-content: space-between; margin-bottom: 16px; }
.insights { display: grid; gap: 18px; grid-template-columns: repeat(3, minmax(0, 1fr)); }
.insights .block { display: flex; flex-direction: column; padding: 22px; }
.insights h2 { font-size: 1.15rem; }
.insights p { color: rgba(var(--v-theme-on-surface), .74); margin: 4px 0 0; }
.weekdays { display: grid; flex: 1; gap: 6px; grid-template-columns: repeat(7, minmax(0, 1fr)); list-style: none; margin-top: 18px; min-height: 190px; padding: 0; }
.weekdays li { display: flex; flex-direction: column; font-size: .85rem; gap: 6px; text-align: center; }
.weekdays b { font-weight: 550; }
.weekday-value { color: rgba(var(--v-theme-on-surface), .72); font-size: .74rem; font-variant-numeric: tabular-nums; min-height: 1.3em; white-space: nowrap; }
.weekday-track { align-items: flex-end; display: flex; flex: 1; justify-content: center; }
.weekday-track i { animation: rise .55s cubic-bezier(.2, .8, .2, 1) backwards; background: color-mix(in srgb, rgb(var(--v-theme-primary)) 58%, rgb(var(--v-theme-surface))); border-radius: 4px 4px 0 0; max-width: 34px; transform-origin: bottom; transition: height .5s cubic-bezier(.2, .8, .2, 1); width: 80%; }
.weekdays .best i { background: rgb(var(--v-theme-primary)); }
.weekdays .best b { font-weight: 700; }
.split { display: flex; gap: 3px; height: 18px; margin: 18px 0 10px; }
.split i { animation: widen .6s cubic-bezier(.2, .8, .2, 1) backwards; background: var(--key); border-radius: 4px; flex-basis: 0; min-width: 5px; transform-origin: left; transition: flex-grow .5s cubic-bezier(.2, .8, .2, 1); }
.is-returning, .is-confirmed { --key: rgb(var(--v-theme-primary)); }
.is-new, .is-pending { --key: rgb(var(--v-theme-secondary)); }
.is-shipped { --key: color-mix(in srgb, rgb(var(--v-theme-primary)) 48%, rgb(var(--v-theme-surface))); }
.has-key { padding-left: 22px; position: relative; }
.has-key::before { background: var(--key); border-radius: 4px; content: ''; height: 12px; left: 0; position: absolute; top: 6px; width: 12px; }
.lines > div, .flow button { align-items: center; display: flex; gap: 12px; justify-content: space-between; min-height: 58px; }
.lines > div + div, .flow button + button, .flow + .lines { border-top: 1px solid rgba(var(--v-theme-on-surface), .1); }
.lines small, .flow small { color: rgba(var(--v-theme-on-surface), .7); display: block; font-size: .87rem; }
.lines dd, .flow strong { font-variant-numeric: tabular-nums; font-weight: 700; margin: 0; white-space: nowrap; }
.lines dt { min-width: 0; }
.lines a, .ranking-text a { color: rgb(var(--v-theme-primary)); font-weight: 650; text-underline-offset: 3px; }
.flow button { padding: 0; background: transparent; border: 0; color: inherit; cursor: pointer; font: inherit; text-align: left; width: 100%; }
.flow button:disabled { cursor: default; opacity: .55; }
.flow button:focus-visible { outline: 3px solid rgba(var(--v-theme-primary), .4); }
@keyframes rise { from { transform: scaleY(0); } }
@keyframes widen { from { transform: scaleX(0); } }
.month-grid { display: grid; gap: 6px; grid-template-columns: repeat(12, minmax(0, 1fr)); margin-top: 16px; }
.month { background: transparent; border: 0; border-radius: 12px; color: inherit; cursor: pointer; display: grid; font: inherit; gap: 2px; justify-items: center; padding: 10px 2px; transition: background-color .18s ease; }
.month-track { align-items: flex-end; display: flex; height: 84px; justify-content: center; margin-bottom: 6px; width: 100%; }
.month-track i { background: color-mix(in srgb, rgb(var(--v-theme-primary)) 58%, rgb(var(--v-theme-surface))); border-radius: 4px 4px 0 0; display: block; transition: height .45s cubic-bezier(.2, .8, .2, 1); width: min(32px, 70%); }
.month > span:last-child { color: rgba(var(--v-theme-on-surface), .72); font-size: .82rem; font-variant-numeric: tabular-nums; white-space: nowrap; }
.month[aria-pressed="true"] { background: rgba(var(--v-theme-primary), .1); }
.month[aria-pressed="true"] i { background: rgb(var(--v-theme-primary)); }
.month:focus-visible { outline: 3px solid rgba(var(--v-theme-primary), .4); }
.ranking { column-gap: 40px; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); list-style: none; padding: 0; }
.ranking li { align-items: center; display: grid; gap: 8px 14px; grid-template-columns: 28px minmax(0, 1fr) auto; padding: 12px 0; }
.ranking-place { color: rgb(var(--v-theme-primary)); font-size: 1.15rem; font-variant-numeric: tabular-nums; font-weight: 700; }
.ranking-text a { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.ranking-value { display: grid; justify-items: end; }
.ranking-value > span { align-items: center; color: rgba(var(--v-theme-on-surface), .7); display: flex; font-size: .9rem; font-variant-numeric: tabular-nums; gap: 10px; }
.ranking-text { display: grid; min-width: 0; }
.ranking-text b { font-weight: 650; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.ranking-text span { color: rgba(var(--v-theme-on-surface), .7); font-size: .9rem; }
.ranking strong { font-variant-numeric: tabular-nums; white-space: nowrap; }
.ranking-track { background: rgba(var(--v-theme-on-surface), .08); border-radius: 3px; grid-column: 1 / -1; height: 6px; overflow: hidden; }
.ranking-track i { animation: widen .6s cubic-bezier(.2, .8, .2, 1) backwards; transform-origin: left; background: rgb(var(--v-theme-primary)); border-radius: 3px; display: block; height: 100%; transition: width .45s cubic-bezier(.2, .8, .2, 1); }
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
  .facts dd { justify-content: flex-start; }
  .insights { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .insights > :last-child { grid-column: 1 / -1; }
}
@media (max-width: 700px) {
  .side { flex-direction: column; }


  .insights { grid-template-columns: minmax(0, 1fr); }
  .hero, .block { padding: 20px 16px; }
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
