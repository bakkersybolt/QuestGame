<script setup lang="ts">
/**
 * The legend of the game map, like `speelveld/map.html` from the brainstorm, with lucide icons instead of colour
 * swatches and emoji (the map colours live in the SVG; the screen uses theme classes only).
 */
import { CircleDashed, Footprints, Home, Route, TreeDeciduous, Waves } from '@lucide/vue'
import type { Component } from 'vue'

interface LegendItem {
  icon: Component
  label: string
  iconClass: string
}

const items: LegendItem[] = [
  { icon: Home, label: 'Basis (jouw adres)', iconClass: 'text-primary-ink' },
  { icon: CircleDashed, label: 'Waarschuwingszone: lampje oranje', iconClass: 'text-warning' },
  { icon: CircleDashed, label: 'Grens: lampje rood', iconClass: 'text-destructive' },
  { icon: Waves, label: 'Water en sloten', iconClass: 'text-muted-foreground' },
  { icon: Route, label: 'Weg', iconClass: 'text-muted-foreground' },
  { icon: Footprints, label: 'Pad', iconClass: 'text-muted-foreground' },
  { icon: TreeDeciduous, label: 'Bomen en bomensingel', iconClass: 'text-muted-foreground' },
]
</script>

<template>
  <ul class="flex flex-col gap-1.5 text-sm" data-testid="map-legend">
    <li v-for="item in items" :key="item.label" class="flex items-center gap-2">
      <component :is="item.icon" :class="['size-4 shrink-0', item.iconClass]" aria-hidden="true" />
      {{ item.label }}
    </li>
  </ul>
</template>
