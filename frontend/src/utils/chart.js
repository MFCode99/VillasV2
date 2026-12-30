// Round axis steps (1, 2, 2.5 or 5 times a power of ten) that always cover the largest value.
export function niceScale(largest, steps = 4) {
  const value = Number(largest) || 0
  if (value <= 0) return { max: 1, ticks: [0] }
  const power = 10 ** Math.floor(Math.log10(value / steps))
  const step = [1, 2, 2.5, 5, 10].find(factor => factor * power * steps >= value) * power
  const count = Math.ceil(value / step - 1e-9)
  return { max: step * count, ticks: Array.from({ length: count + 1 }, (_, index) => step * index) }
}

export function runningTotal(values) {
  let sum = 0
  return values.map(value => (sum += Number(value) || 0))
}
