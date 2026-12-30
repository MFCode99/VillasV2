import { onBeforeUnmount, ref, watch } from 'vue'

// Counts from the previous value to the new one. Jumps straight there with reduced motion or in a hidden tab.
export function useCountUp(source, duration = 700) {
  const shown = ref(Number(source()) || 0)
  let frame = 0
  let guard = 0
  const stop = () => { cancelAnimationFrame(frame); clearTimeout(guard) }
  watch(source, value => {
    stop()
    const target = Number(value) || 0
    const from = shown.value
    if (from === target) return
    if (document.hidden || window.matchMedia('(prefers-reduced-motion: reduce)').matches) { shown.value = target; return }
    const started = performance.now()
    const step = time => {
      const progress = Math.min(1, Math.max(0, (time - started) / duration))
      shown.value = progress === 1 ? target : from + (target - from) * (1 - (1 - progress) ** 4)
      if (progress < 1) frame = requestAnimationFrame(step)
    }
    frame = requestAnimationFrame(step)
    // Frames pause when the tablet sleeps, so the exact value never depends on them.
    guard = setTimeout(() => { stop(); shown.value = target }, duration + 150)
  })
  onBeforeUnmount(stop)
  return shown
}
