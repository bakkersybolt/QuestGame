<script setup lang="ts">
/**
 * Step 4, Kaart: the game map with the legend and the list of numbered targets beside it (like `map.html`), and
 * "playfield.json downloaden". Presentational: the view loads the SVG with `usePlayfieldMap` and handles `download`.
 */
import { Download, LoaderCircle, RefreshCw } from '@lucide/vue'
import { computed } from 'vue'

import MapLegend from '@/components/play-area/MapLegend.vue'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { formatDistanceDirection } from '@/lib/compass'
import { placeKindIcon } from '@/lib/places'
import type { PlayArea } from '@/types'

const props = defineProps<{
  playArea: PlayArea
  /** SVG text from `GET /play-area/map.svg`; null while not loaded. */
  svg: string | null
  loading?: boolean
  error?: string | null
  downloading?: boolean
}>()

const emit = defineEmits<{
  download: []
  retry: []
}>()

/** Only the numbered (switched-on) targets are on the map. */
const targets = computed(() => props.playArea.places.filter((p) => p.number !== null))
</script>

<template>
  <div class="grid gap-4 lg:grid-cols-[minmax(0,1fr)_20rem]" data-testid="game-map-panel">
    <Card class="overflow-hidden p-2">
      <Skeleton v-if="loading && !svg" class="aspect-square w-full" />
      <Alert v-else-if="error" variant="destructive" data-testid="game-map-error">
        <AlertDescription class="flex flex-wrap items-center gap-2">
          {{ error }}
          <Button variant="outline" size="sm" @click="emit('retry')">
            <RefreshCw aria-hidden="true" /> Opnieuw proberen
          </Button>
        </AlertDescription>
      </Alert>
      <!--
        Safe to inline with v-html: the SVG is made by our own backend (services/play_area_map.py) from OSM data and
        target names, and the backend escapes every text it writes into it. It never contains user-supplied markup
        from another source, and it is fetched over our own authenticated API (not from an arbitrary URL).
        Inline (instead of <img>) keeps the map fonts and filters and lets the e2e test read it.
      -->
      <!-- eslint-disable-next-line vue/no-v-html -- trusted SVG from our own backend, see the comment above -->
      <div v-else-if="svg" class="game-map w-full" data-testid="game-map-svg" v-html="svg" />
      <p v-else class="text-muted-foreground p-4 text-sm">Nog geen kaart. Maak eerst een voorstel bij Doelen.</p>
    </Card>

    <Card class="flex flex-col gap-4 p-4">
      <div>
        <h2 class="text-lg font-bold">Speelveld</h2>
        <p class="text-muted-foreground text-sm">
          <span v-if="playArea.address">{{ playArea.address }}<br /></span>
          Straal {{ Math.round(playArea.radius_m) }} m · waarschuwing vanaf
          {{ Math.round(playArea.warning_radius_m) }} m
        </p>
      </div>

      <section>
        <h3 class="text-muted-foreground mb-2 text-xs font-bold tracking-wide uppercase">Questdoelen</h3>
        <p v-if="targets.length === 0" class="text-muted-foreground text-sm" data-testid="game-map-no-targets">
          Geen doelen gevonden; voeg zelf doelen toe.
        </p>
        <ol v-else class="flex flex-col gap-1.5 text-sm" data-testid="game-map-targets">
          <li
            v-for="place in targets"
            :key="place.id"
            class="grid grid-cols-[1.5rem_1rem_minmax(0,1fr)_auto] items-center gap-2"
          >
            <span
              class="bg-primary text-primary-foreground flex size-6 items-center justify-center rounded-full text-xs font-bold"
            >
              {{ place.number }}
            </span>
            <component :is="placeKindIcon(place.kind)" class="size-4" aria-hidden="true" />
            <span class="truncate">{{ place.name }}</span>
            <span class="text-muted-foreground text-xs tabular-nums">
              {{ formatDistanceDirection(place.distance_m, place.direction) }}
            </span>
          </li>
        </ol>
      </section>

      <section>
        <h3 class="text-muted-foreground mb-2 text-xs font-bold tracking-wide uppercase">Legenda</h3>
        <MapLegend />
      </section>

      <Button variant="outline" data-testid="playfield-download" :disabled="downloading" @click="emit('download')">
        <LoaderCircle v-if="downloading" class="animate-spin" aria-hidden="true" />
        <Download v-else aria-hidden="true" />
        playfield.json downloaden
      </Button>
      <p class="text-muted-foreground text-xs">Kaartdata © OpenStreetMap-bijdragers (ODbL)</p>
    </Card>
  </div>
</template>

<style scoped>
.game-map :deep(svg) {
  display: block;
  width: 100%;
  height: auto;
  border-radius: 0.5rem;
}
</style>
