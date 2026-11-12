<script setup lang="ts">
/**
 * The meter "Communicatie-energie" on #2: 10 blocks of which `ceil(energy / 10)` are lit, and the percentage as a
 * whole number. Below the first contact (35%) the lit blocks are red, above it gold; the top lit block blinks while
 * the meter is not full. Panel style: a screen with blocks on a metal plate (sketch 3b).
 */
import { computed } from 'vue'

import MetalPlate from './MetalPlate.vue'
import { ENERGY_BLOCKS, FIRST_CONTACT_ENERGY, energyBlocks, energyPercent } from './consoleDisplay'

const props = defineProps<{ energy: number }>()

const percent = computed(() => energyPercent(props.energy))
const lit = computed(() => energyBlocks(props.energy))
const low = computed(() => percent.value < FIRST_CONTACT_ENERGY)
</script>

<template>
  <MetalPlate class="flex min-h-0 flex-col items-center gap-3 p-4" data-testid="energy-gauge" :data-lit="lit">
    <div class="panel-label text-center text-xl leading-tight">Communicatie-<br />energie</div>
    <div class="panel-bezel flex w-24 flex-1 p-2">
      <div
        class="panel-glass flex flex-1 flex-col-reverse gap-1.5 p-2"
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
          class="min-h-3 flex-1 rounded-sm transition-colors duration-700 motion-reduce:transition-none"
          :class="[
            i > lit ? 'panel-energy-off' : low ? 'panel-energy-low' : 'panel-energy-on',
            i === lit && percent < 100 ? 'panel-blink' : '',
          ]"
          :data-lit="i <= lit"
          data-testid="energy-block"
        />
      </div>
    </div>
    <div class="panel-bezel p-1.5">
      <div class="panel-glass panel-screen-gold px-4 text-3xl tabular-nums" data-testid="energy-percent">
        {{ percent }}%
      </div>
    </div>
  </MetalPlate>
</template>
