<script setup lang="ts">
/**
 * The meter "Communicatie-energie" on #2: 10 blocks of which `ceil(energy / 10)` are lit, and the percentage as a
 * whole number. Below the first contact (35%) the lit blocks are red and the lowest blinks; above it gold.
 */
import { computed } from 'vue'

import { ENERGY_BLOCKS, FIRST_CONTACT_ENERGY, energyBlocks, energyPercent } from './consoleDisplay'

const props = defineProps<{ energy: number }>()

const percent = computed(() => energyPercent(props.energy))
const lit = computed(() => energyBlocks(props.energy))
const low = computed(() => percent.value < FIRST_CONTACT_ENERGY)
</script>

<template>
  <div
    class="bg-card border-accent/60 flex min-h-0 flex-col items-center gap-3 rounded-2xl border-2 p-4"
    data-testid="energy-gauge"
    :data-lit="lit"
  >
    <div class="text-center text-lg leading-tight font-black">Communicatie-<br />energie</div>
    <div
      class="bg-background border-accent flex w-18 flex-1 flex-col-reverse gap-1.5 rounded-full border-2 p-2"
      role="meter"
      aria-label="Communicatie-energie"
      :aria-valuenow="percent"
      aria-valuemin="0"
      aria-valuemax="100"
      :aria-valuetext="`${percent} procent`"
    >
      <div
        v-for="i in ENERGY_BLOCKS"
        :key="i"
        class="min-h-3 flex-1 rounded-md transition-colors duration-700 motion-reduce:transition-none"
        :class="[i > lit ? 'bg-muted' : low ? 'bg-primary' : 'bg-accent', i === 1 && i <= lit && low ? 'blink' : '']"
        :data-lit="i <= lit"
        data-testid="energy-block"
      />
    </div>
    <div class="text-2xl font-black tabular-nums" data-testid="energy-percent">{{ percent }}%</div>
  </div>
</template>

<style scoped>
@keyframes blink {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.3;
  }
}
.blink {
  animation: blink 1.1s ease-in-out infinite;
}
@media (prefers-reduced-motion: reduce) {
  .blink {
    animation: none;
  }
}
</style>
