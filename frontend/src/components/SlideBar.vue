<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'

const props = defineProps({
  items: { type: Array, required: true }, // { value, title, icon }
  modelValue: { type: String, default: null },
  label: { type: String, required: true },
  secondary: { type: Boolean, default: false },
})
const emit = defineEmits(['update:modelValue'])
const track = ref(null)
const overflow = ref(false)
const thumb = ref({ width: 100, left: 0 })
const atStart = ref(true)
const atEnd = ref(true)
let observer

function measure() {
  const el = track.value
  if (!el) return
  const hidden = el.scrollWidth - el.clientWidth
  overflow.value = hidden > 4
  atStart.value = el.scrollLeft <= 4
  atEnd.value = el.scrollLeft >= hidden - 4
  const width = el.clientWidth / el.scrollWidth * 100
  thumb.value = { width, left: hidden > 0 ? Math.min(1, Math.max(0, el.scrollLeft / hidden)) * (100 - width) : 0 }
}
function showSelected(behavior = 'smooth') {
  const el = track.value
  const chosen = el?.querySelector('[aria-pressed="true"]')
  // Moves only the bar; scrollIntoView would also move the page.
  if (chosen) el.scrollTo({ left: chosen.offsetLeft - (el.clientWidth - chosen.offsetWidth) / 2, behavior })
  measure()
}
function page(direction) { track.value.scrollBy({ left: direction * track.value.clientWidth * .75, behavior: 'smooth' }) }
watch(() => props.modelValue, async () => { await nextTick(); showSelected() })
watch(() => props.items.map(item => item.value).join('|'), async () => { await nextTick(); showSelected('auto') })
onMounted(() => {
  observer = new ResizeObserver(measure)
  observer.observe(track.value)
  showSelected('auto')
})
onBeforeUnmount(() => observer?.disconnect())
</script>

<template>
  <div class="slide-bar" :class="{ 'is-secondary': secondary, 'fade-start': !atStart, 'fade-end': !atEnd }" @touchstart.stop @touchmove.stop @touchend.stop>
    <button v-if="overflow" type="button" class="slide-arrow" aria-label="Ver anteriores" :disabled="atStart" @click="page(-1)"><v-icon>mdi-chevron-left</v-icon></button>
    <div class="slide-window">
      <div ref="track" class="slide-track" role="group" :aria-label="label" @scroll.passive="measure">
        <button v-for="item in items" :key="item.value ?? 'all'" type="button" class="slide-item" :aria-pressed="item.value === modelValue" @click="emit('update:modelValue', item.value)"><v-icon v-if="item.icon" size="20">{{ item.icon }}</v-icon>{{ item.title }}</button>
      </div>
      <div v-if="overflow" class="slide-position" aria-hidden="true"><i :style="{ width: `${thumb.width}%`, left: `${thumb.left}%` }" /></div>
    </div>
    <button v-if="overflow" type="button" class="slide-arrow" aria-label="Ver seguintes" :disabled="atEnd" @click="page(1)"><v-icon>mdi-chevron-right</v-icon></button>
  </div>
</template>

<style scoped>
.slide-bar { --chosen: var(--v-theme-primary); --on-chosen: var(--v-theme-on-primary); align-items: flex-start; display: flex; gap: 6px; min-width: 0; }
.is-secondary { --chosen: var(--v-theme-secondary); --on-chosen: var(--v-theme-on-secondary); }
.slide-window { flex: 1; min-width: 0; }
.slide-track { --start: 0px; --end: 0px; display: flex; gap: 8px; mask-image: linear-gradient(to right, transparent, #000 var(--start), #000 calc(100% - var(--end)), transparent); -webkit-mask-image: linear-gradient(to right, transparent, #000 var(--start), #000 calc(100% - var(--end)), transparent); overflow-x: auto; overscroll-behavior-x: contain; padding: 3px; position: relative; scroll-padding-inline: 32px; scroll-snap-type: x proximity; scrollbar-width: none; -webkit-overflow-scrolling: touch; }
.slide-track::-webkit-scrollbar { display: none; }
.fade-start .slide-track { --start: 36px; }
.fade-end .slide-track { --end: 36px; }
.slide-item { align-items: center; background: rgb(var(--v-theme-surface)); border: 1px solid rgba(var(--v-theme-on-surface), .16); border-radius: 999px; color: rgb(var(--v-theme-on-surface)); cursor: pointer; display: inline-flex; flex: 0 0 auto; font: inherit; font-weight: 600; gap: 8px; min-height: 46px; padding: 0 18px 0 14px; scroll-snap-align: start; transition: background-color .2s ease, border-color .2s ease, color .2s ease; white-space: nowrap; }
.slide-item .v-icon { opacity: .75; }
.is-secondary .slide-item { min-height: 44px; }
.slide-item[aria-pressed="true"] { background: rgb(var(--chosen)); border-color: rgb(var(--chosen)); color: rgb(var(--on-chosen)); }
.slide-item[aria-pressed="true"] .v-icon { opacity: 1; }
.slide-item:focus-visible, .slide-arrow:focus-visible { outline: 3px solid rgba(var(--v-theme-primary), .4); outline-offset: -1px; }
.slide-position { background: rgba(var(--v-theme-on-surface), .1); border-radius: 2px; height: 4px; margin: 8px auto 0; overflow: hidden; position: relative; width: 96px; }
.slide-position i { background: rgb(var(--chosen)); border-radius: 2px; height: 100%; position: absolute; top: 0; }
.slide-arrow { align-items: center; background: transparent; border: 0; border-radius: 50%; color: rgb(var(--v-theme-primary)); cursor: pointer; display: none; flex: 0 0 auto; height: 44px; justify-content: center; margin-top: 4px; width: 44px; }
.slide-arrow:disabled { opacity: .3; }
@media (hover: hover) and (pointer: fine) { .slide-arrow { display: inline-flex; } }
@media (max-width: 700px) {
  /* On the phone the bar runs to both edges of the screen. */
  .slide-bar { margin-inline: -16px; }
  .slide-track { padding-inline: 16px; }
  .slide-item { font-size: .95rem; }
}
</style>
