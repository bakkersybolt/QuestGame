<script setup lang="ts">
/** A tiny line without axes: the course of one measurement on the Debug tab. */
import { computed } from 'vue'

const props = withDefaults(defineProps<{ values: number[]; width?: number; height?: number }>(), {
  width: 120,
  height: 28,
})

const path = computed(() => {
  const values = props.values
  if (values.length < 2) return ''
  const min = Math.min(...values)
  const max = Math.max(...values)
  const span = max - min || 1
  const step = props.width / (values.length - 1)
  return values
    .map((v, i) => {
      const x = i * step
      const y = props.height - 2 - ((v - min) / span) * (props.height - 4)
      return `${i === 0 ? 'M' : 'L'}${x.toFixed(1)},${y.toFixed(1)}`
    })
    .join(' ')
})
</script>

<template>
  <svg
    :width="width"
    :height="height"
    :viewBox="`0 0 ${width} ${height}`"
    class="text-primary-ink shrink-0"
    aria-hidden="true"
    :data-points="values.length"
  >
    <path v-if="path" :d="path" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round" />
  </svg>
</template>
