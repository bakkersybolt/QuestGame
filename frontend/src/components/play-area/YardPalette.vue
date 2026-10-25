<script setup lang="ts">
/**
 * Stap 2 Erf: the fixed palette of yard features, grouped into points, lines and areas. Choosing a kind starts
 * placing it (`YardEditor`): a point with a click on the map, a line or area by drawing it. Choosing it again stops.
 */
import { computed } from 'vue'

import { Button } from '@/components/ui/button'
import { YARD_GEOMETRY_LABELS, YARD_KINDS, YARD_PALETTE, type YardGeometryType } from '@/lib/yard'
import type { YardKind } from '@/types'

const active = defineModel<YardKind | null>({ default: null })

const GROUPS: YardGeometryType[] = ['Point', 'LineString', 'Polygon']

const groups = computed(() =>
  GROUPS.map((geometry) => ({
    geometry,
    label: YARD_GEOMETRY_LABELS[geometry],
    kinds: YARD_KINDS.filter((kind) => YARD_PALETTE[kind].geometry === geometry),
  })),
)

const hint = computed(() => {
  if (!active.value) return 'Kies een onderdeel en zet het op de kaart.'
  const item = YARD_PALETTE[active.value]
  if (item.geometry === 'Point') return `Klik op de kaart waar de ${item.label.toLowerCase()} staat.`
  if (item.geometry === 'LineString')
    return `Klik de punten van de ${item.label.toLowerCase()} aan en klik op het laatste punt om te stoppen.`
  return `Klik de hoeken van het vlak aan en klik op het eerste punt om het te sluiten.`
})

function choose(kind: YardKind): void {
  active.value = active.value === kind ? null : kind
}
</script>

<template>
  <div class="flex flex-col gap-3" data-testid="yard-palette">
    <div v-for="group in groups" :key="group.geometry" class="flex flex-col gap-1.5">
      <h3 class="text-muted-foreground text-xs font-semibold tracking-wide uppercase">{{ group.label }}</h3>
      <div class="grid grid-cols-2 gap-1.5 sm:grid-cols-3 lg:grid-cols-2">
        <Button
          v-for="kind in group.kinds"
          :key="kind"
          type="button"
          size="sm"
          :variant="active === kind ? 'default' : 'outline'"
          class="justify-start"
          :aria-pressed="active === kind"
          :data-testid="`yard-palette-${kind}`"
          @click="choose(kind)"
        >
          <component :is="YARD_PALETTE[kind].icon" aria-hidden="true" />
          {{ YARD_PALETTE[kind].label }}
        </Button>
      </div>
    </div>
    <p class="text-muted-foreground text-sm" data-testid="yard-palette-hint">{{ hint }}</p>
  </div>
</template>
