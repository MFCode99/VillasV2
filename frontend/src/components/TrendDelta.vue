<script setup>
import { computed } from 'vue'
const props = defineProps({ current: { type: [Number, String], default: 0 }, previous: { type: [Number, String], default: 0 } })
const change = computed(() => {
  const before = Number(props.previous || 0)
  return before ? (Number(props.current || 0) - before) / before * 100 : null
})
const text = computed(() => new Intl.NumberFormat('pt-PT', { maximumFractionDigits: Math.abs(change.value) < 10 ? 1 : 0, useGrouping: 'always' }).format(Math.abs(change.value)))
</script>

<template>
  <span v-if="change !== null" class="trend" :class="change > 0 ? 'is-up' : change < 0 ? 'is-down' : ''" :aria-label="`${change > 0 ? 'Subiu' : change < 0 ? 'Desceu' : 'Igual,'} ${text}%`"><v-icon size="18">{{ change > 0 ? 'mdi-trending-up' : change < 0 ? 'mdi-trending-down' : 'mdi-minus' }}</v-icon>{{ text }}%</span>
</template>

<style scoped>
.trend { align-items: center; color: rgba(var(--v-theme-on-surface), .7); display: inline-flex; font-size: .9rem; font-variant-numeric: tabular-nums; font-weight: 650; gap: 4px; white-space: nowrap; }
.is-up { color: rgb(var(--v-theme-success)); }
.is-down { color: rgb(var(--v-theme-error)); }
</style>
