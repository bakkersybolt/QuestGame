<script setup lang="ts">
/**
 * Stap 1 Grenzen: sliders for the radius of the circle around the base (20–150 m) and the warning margin
 * (0 < margin < radius). The map draws the circle and its orange inner ring live from these values.
 * Native range inputs: there is no shadcn Slider in `components/ui/` yet.
 */
import { computed, useId } from 'vue'

const RADIUS_MIN_M = 20
const RADIUS_MAX_M = 150
const MARGIN_MIN_M = 1

const radius = defineModel<number>('radius', { required: true })
const margin = defineModel<number>('margin', { required: true })

const radiusId = useId()
const marginId = useId()

const marginMax = computed(() => radius.value - 1)
const warningFrom = computed(() => radius.value - margin.value)

function onRadius(event: Event): void {
  const value = Number((event.target as HTMLInputElement).value)
  radius.value = value
  // The margin stays smaller than the radius.
  if (margin.value >= value) margin.value = value - 1
}

function onMargin(event: Event): void {
  margin.value = Math.min(Number((event.target as HTMLInputElement).value), marginMax.value)
}
</script>

<template>
  <div class="flex flex-col gap-4" data-testid="boundary-controls">
    <div class="flex flex-col gap-1.5">
      <div class="flex items-baseline justify-between gap-2">
        <label :for="radiusId" class="text-sm font-medium">Straal van de cirkel</label>
        <span class="text-sm tabular-nums" data-testid="boundary-radius-value">{{ radius }} m</span>
      </div>
      <input
        :id="radiusId"
        type="range"
        class="accent-primary w-full"
        :min="RADIUS_MIN_M"
        :max="RADIUS_MAX_M"
        step="5"
        :value="radius"
        data-testid="boundary-radius"
        @input="onRadius"
      />
    </div>
    <div class="flex flex-col gap-1.5">
      <div class="flex items-baseline justify-between gap-2">
        <label :for="marginId" class="text-sm font-medium">Waarschuwingsmarge</label>
        <span class="text-sm tabular-nums" data-testid="boundary-margin-value">{{ margin }} m</span>
      </div>
      <input
        :id="marginId"
        type="range"
        class="accent-primary w-full"
        :min="MARGIN_MIN_M"
        :max="marginMax"
        step="1"
        :value="margin"
        data-testid="boundary-margin"
        @input="onMargin"
      />
    </div>
    <p class="text-muted-foreground text-sm" data-testid="boundary-summary">
      Vanaf {{ warningFrom }} m van de basis gaat het lampje oranje, buiten {{ radius }} m rood.
    </p>
  </div>
</template>
