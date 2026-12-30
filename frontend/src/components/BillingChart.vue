<script setup>
import { computed, ref, watch } from 'vue'
import { niceScale, runningTotal } from '../utils/chart'

const props = defineProps({
  rows: { type: Array, required: true }, // { key, label, axis, revenue, orders, units }
  previous: { type: Array, default: () => [] }, // { key, revenue, orders, units }
  currentKey: { type: Number, default: null }, // last day or month with data while the period is running
  annual: { type: Boolean, default: false },
  currentName: { type: String, required: true },
  previousName: { type: String, required: true },
  formats: { type: Object, required: true }, // { revenue, orders, units, compactMoney, number }
})
const emit = defineEmits(['open'])
const metric = ref('revenue')
const mode = ref('bars')
const focusedKey = ref(null)
const metrics = [{ value: 'revenue', title: 'Valor' }, { value: 'orders', title: 'Encomendas' }, { value: 'units', title: 'Unidades' }]
const modes = computed(() => [{ value: 'bars', title: props.annual ? 'Por mês' : 'Por dia', icon: 'mdi-chart-bar' }, { value: 'total', title: 'Acumulado', icon: 'mdi-chart-line' }])

const cumulative = computed(() => mode.value === 'total')
const previousValues = computed(() => props.rows.map((_, index) => Number(props.previous[index]?.[metric.value] || 0)))
const plainValues = computed(() => props.rows.map(row => Number(row[metric.value] || 0)))
const isFuture = row => props.currentKey !== null && row.key > props.currentKey
const points = computed(() => {
  const now = cumulative.value ? runningTotal(plainValues.value) : plainValues.value
  const before = cumulative.value ? runningTotal(previousValues.value) : previousValues.value
  return props.rows.map((row, index) => ({ ...row, value: now[index], before: before[index], future: isFuture(row) }))
})
const hasPrevious = computed(() => previousValues.value.some(Boolean))
const scale = computed(() => niceScale(Math.max(0, ...points.value.map(point => Math.max(point.value, point.before)))))
const height = value => value / scale.value.max * 100
const center = index => (index + .5) / points.value.length * 100
const path = (list, field) => list.map((point, index) => `${index ? 'L' : 'M'}${center(index)} ${100 - height(point[field])}`).join('')
const reached = computed(() => points.value.filter(point => !point.future))
const linePath = computed(() => path(reached.value, 'value'))
const areaPath = computed(() => reached.value.length ? `${linePath.value}L${center(reached.value.length - 1)} 100L${center(0)} 100Z` : '')
const previousPath = computed(() => path(points.value, 'before'))
const best = computed(() => points.value.reduce((top, point) => point.value > (top?.value || 0) ? point : top, null))
const focused = computed(() => points.value.find(point => point.key === focusedKey.value) || (cumulative.value ? reached.value.at(-1) : best.value) || points.value[0])
const focusedIndex = computed(() => points.value.indexOf(focused.value))
const format = value => props.formats[metric.value](value)
const tickLabel = value => metric.value === 'revenue' ? props.formats.compactMoney(value) : props.formats.number(value)
const ticks = computed(() => scale.value.ticks.filter(tick => metric.value === 'revenue' || Number.isInteger(tick)))

// Sliding a finger along the chart moves the reading; vertical movement still scrolls the page.
function follow(event) {
  if (event.type === 'pointermove' && event.pointerType !== 'mouse' && !event.buttons) return
  const box = event.currentTarget.getBoundingClientRect()
  const index = Math.floor((event.clientX - box.left) / box.width * points.value.length)
  focusedKey.value = points.value[Math.min(points.value.length - 1, Math.max(0, index))]?.key ?? null
}
watch(() => props.rows, () => { focusedKey.value = null })
</script>

<template>
  <div class="billing-chart">
    <div class="tools">
      <div class="seg" role="group" aria-label="O que mostrar"><button v-for="item in metrics" :key="item.value" type="button" :aria-pressed="metric === item.value" @click="metric = item.value">{{ item.title }}</button></div>
      <div class="seg" role="group" aria-label="Como mostrar"><button v-for="item in modes" :key="item.value" type="button" :aria-pressed="mode === item.value" @click="mode = item.value; focusedKey = null"><v-icon size="20" start>{{ item.icon }}</v-icon>{{ item.title }}</button></div>
    </div>

    <div class="reading" aria-live="polite">
      <div><span>{{ cumulative ? `Até ${focused.label}` : focused.label }}<template v-if="!cumulative && best && focused.key === best.key">, o melhor {{ annual ? 'mês' : 'dia' }}</template></span><strong>{{ focused.future ? 'Ainda não chegou' : format(focused.value) }}</strong></div>
      <div v-if="hasPrevious"><span class="key-before">{{ previousName }}</span><strong>{{ format(focused.before) }}</strong></div>
      <button v-if="annual && !focused.future" type="button" class="open-month" @click="emit('open', focused.key)">Abrir mês<v-icon size="20">mdi-chevron-right</v-icon></button>
    </div>

    <div class="plot">
      <div class="grid" aria-hidden="true"><div v-for="tick in ticks" :key="tick" :style="{ bottom: `${height(tick)}%` }"><span>{{ tickLabel(tick) }}</span></div></div>
      <div class="columns" role="group" :aria-label="`${currentName}. Deslize o dedo para ver cada ${annual ? 'mês' : 'dia'}.`" @pointerdown="follow" @pointermove="follow" @touchstart.stop @touchmove.stop @touchend.stop>
        <button v-for="(point, index) in points" :key="point.key" type="button" class="column" :class="{ active: point.key === focused.key }" :aria-pressed="point.key === focused.key" :aria-label="`${point.label}: ${format(point.value)}`" @focus="focusedKey = point.key">
          <template v-if="!cumulative">
            <i :style="{ height: `${point.value ? Math.max(1.5, height(point.value)) : 0}%`, animationDelay: `${index * 14}ms` }" />
            <b v-if="point.before" :style="{ bottom: `${height(point.before)}%` }" />
          </template>
        </button>
        <template v-if="cumulative">
          <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
            <path v-if="hasPrevious" class="line-before" :d="previousPath" />
            <path class="area" :d="areaPath" />
            <path class="line-now" :d="linePath" />
          </svg>
          <span v-if="!focused.future" class="dot" :style="{ left: `${center(focusedIndex)}%`, bottom: `${height(focused.value)}%` }" aria-hidden="true" />
        </template>
      </div>
      <div class="axis" aria-hidden="true"><span v-for="point in points" :key="point.key" :class="{ active: point.key === focused.key }">{{ point.axis }}</span></div>
    </div>
    <div v-if="hasPrevious" class="legend"><span class="key-now">{{ currentName }}</span><span class="key-before">{{ previousName }}</span></div>
  </div>
</template>

<style scoped>
.billing-chart { --now: rgb(var(--v-theme-primary)); --before: rgb(var(--v-theme-secondary)); --soft: color-mix(in srgb, var(--now) 58%, rgb(var(--v-theme-surface))); }
.tools { display: flex; flex-wrap: wrap; gap: 10px; justify-content: space-between; }
.reading { align-items: flex-end; display: flex; flex-wrap: wrap; gap: 8px 32px; margin: 18px 0 20px; min-height: 52px; }
.reading > div { display: grid; }
.reading span { color: rgba(var(--v-theme-on-surface), .74); font-size: .9rem; }
.reading strong { font-size: 1.3rem; font-variant-numeric: tabular-nums; letter-spacing: -.01em; line-height: 1.3; }
.open-month { align-items: center; background: transparent; border: 0; color: rgb(var(--v-theme-primary)); cursor: pointer; display: inline-flex; font: inherit; font-weight: 650; margin-left: auto; min-height: 44px; }
.plot { padding-left: 58px; position: relative; }
.grid { height: 240px; inset: 0 0 auto 58px; pointer-events: none; position: absolute; }
.grid > div { border-top: 1px solid rgba(var(--v-theme-on-surface), .09); left: 0; position: absolute; right: 0; transition: bottom .45s ease; }
.grid span { color: rgba(var(--v-theme-on-surface), .68); font-size: .8rem; font-variant-numeric: tabular-nums; position: absolute; right: calc(100% + 10px); top: -9px; white-space: nowrap; }
.columns, .axis { display: grid; grid-auto-columns: minmax(0, 1fr); grid-auto-flow: column; }
.columns { height: 240px; position: relative; touch-action: pan-y; user-select: none; }
.column { align-items: flex-end; background: transparent; border: 0; border-radius: 6px 6px 0 0; cursor: pointer; display: flex; height: 100%; justify-content: center; min-width: 0; padding: 0 2px; position: relative; transition: background-color .18s ease; }
.column i { animation: rise .55s cubic-bezier(.2, .8, .2, 1) backwards; background: var(--soft); border-radius: 4px 4px 0 0; display: block; max-width: 44px; transform-origin: bottom; transition: height .5s cubic-bezier(.2, .8, .2, 1), background-color .18s ease; width: 100%; }
.column b { background: var(--before); border-radius: 2px; box-shadow: 0 0 0 1.5px rgb(var(--v-theme-surface)); height: 3px; left: 50%; max-width: 48px; position: absolute; transform: translate(-50%, 50%); transition: bottom .5s cubic-bezier(.2, .8, .2, 1); width: calc(100% - 2px); }
.column.active { background: rgba(var(--v-theme-primary), .09); }
.column.active i { background: var(--now); }
.column:focus-visible { outline: 2px solid var(--now); outline-offset: 1px; }
.columns svg { animation: reveal .9s ease-out; height: 100%; inset: 0; overflow: visible; pointer-events: none; position: absolute; width: 100%; }
.columns path { fill: none; stroke-linejoin: round; stroke-width: 2.5; vector-effect: non-scaling-stroke; }
.columns .line-now { stroke: var(--now); }
.columns .line-before { stroke: var(--before); stroke-dasharray: 5 5; stroke-width: 2; }
.columns .area { fill: rgba(var(--v-theme-primary), .1); stroke: none; }
.dot { background: var(--now); border: 2px solid rgb(var(--v-theme-surface)); border-radius: 50%; height: 14px; margin: 0 0 -7px -7px; pointer-events: none; position: absolute; transition: left .16s ease, bottom .16s ease; width: 14px; }
.axis { color: rgba(var(--v-theme-on-surface), .7); font-size: .82rem; font-variant-numeric: tabular-nums; margin-top: 8px; }
.axis span { display: flex; justify-content: center; white-space: nowrap; width: 100%; }
.axis .active { color: var(--now); font-weight: 700; }
.legend { color: rgba(var(--v-theme-on-surface), .74); display: flex; flex-wrap: wrap; font-size: .9rem; gap: 6px 22px; margin-top: 14px; }
.key-now::before, .key-before::before { background: var(--now); border-radius: 3px; content: ''; display: inline-block; height: 12px; margin-right: 8px; vertical-align: -1px; width: 12px; }
.key-before::before { background: var(--before); height: 3px; vertical-align: 4px; width: 16px; }
@keyframes rise { from { transform: scaleY(0); } }
@keyframes reveal { from { clip-path: inset(-10px 100% -10px -10px); } to { clip-path: inset(-10px); } }
@media (max-width: 700px) {
  .plot { padding-left: 48px; }
  .grid { left: 48px; }
  .column { padding-inline: 1px; }
  .tools .seg { flex: 1 1 100%; }
  .tools .seg button { flex: 1; padding-inline: 8px; }
}
</style>
