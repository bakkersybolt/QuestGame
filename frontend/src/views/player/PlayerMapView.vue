<script setup lang="ts">
/**
 * #11 Kaart (`/kaart`): the yard of the player on the game map in color (`GET /play-area/map.svg`), the places with
 * distance and direction (`GET /player-map`, no address or coordinates), and the "Laatste beeld uit Overzij": the
 * same map, grey, with color that grows with the energy (`overzij_color` = `comm_energy`, 0–100).
 * 409 (no play area yet) → "De kaart is nog niet klaar."
 */
import { ArrowLeft, RefreshCw } from '@lucide/vue'
import { computed, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'

import PlayerTopBar from '@/components/player/PlayerTopBar.vue'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { apiErrorMessage, apiErrorStatus } from '@/composables/useApiError'
import { formatDistance } from '@/lib/compass'
import { api } from '@/services/api'
import { getMapSvg } from '@/services/playArea'
import type { CompassDirection, PlayerMap } from '@/types'

/** Error code table: `GET /player-map` without a polygon. */
const NOT_READY_MESSAGE = 'De kaart is nog niet klaar.'

/** Directions in words for children ("26 m noord"). */
const DIRECTION_WORDS: Record<CompassDirection, string> = {
  N: 'noord',
  NE: 'noordoost',
  E: 'oost',
  SE: 'zuidoost',
  S: 'zuid',
  SW: 'zuidwest',
  W: 'west',
  NW: 'noordwest',
}

const playerMap = ref<PlayerMap | null>(null)
const svg = ref<string | null>(null)
const state = ref<'loading' | 'ready' | 'not_ready' | 'error'>('loading')
const error = ref<string | null>(null)

/**
 * The SVG as an image (not inline): its own ids and fonts stay separate, and the address in its `aria-label` is not
 * read out (the image gets its own `alt`).
 */
const mapSrc = computed(() => (svg.value ? `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg.value)}` : null))
const overzij = computed(() => Math.min(100, Math.max(0, playerMap.value?.overzij_color ?? 0)))
const overzijText = computed(() => {
  if (overzij.value >= 100) return 'in kleur'
  if (overzij.value >= 50) return 'krijgt kleur'
  return 'nog grauw'
})
const firstPlace = computed(() => playerMap.value?.places[0] ?? null)

async function load(): Promise<void> {
  state.value = 'loading'
  error.value = null
  try {
    const [mapResult, svgResult] = await Promise.allSettled([api.get<PlayerMap>('/player-map'), getMapSvg()])
    if (mapResult.status === 'rejected') throw mapResult.reason
    playerMap.value = mapResult.value.data
    // Without the drawing the places still help; the map area then says it could not load.
    svg.value = svgResult.status === 'fulfilled' ? svgResult.value : null
    state.value = 'ready'
  } catch (err) {
    if (apiErrorStatus(err) === 409) {
      state.value = 'not_ready'
      return
    }
    error.value = apiErrorMessage(err, 'De kaart laden lukte niet.')
    state.value = 'error'
  }
}

onMounted(load)
</script>

<template>
  <section
    data-testid="player-map-view"
    :data-state="state"
    class="bg-background text-foreground flex w-full flex-col gap-6 p-4 lg:p-8"
  >
    <PlayerTopBar title="Kaart">
      <template #start>
        <RouterLink
          :to="{ name: 'console' }"
          class="bg-card border-accent/60 hover:bg-muted flex h-14 items-center gap-2 rounded-xl border-2 pr-5 pl-3 text-xl font-black shadow-md"
          data-testid="player-map-back"
        >
          <ArrowLeft class="size-7" aria-hidden="true" />
          Terug
        </RouterLink>
      </template>
    </PlayerTopBar>

    <div v-if="state === 'loading'" class="grid flex-1 gap-6 lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
      <Skeleton class="aspect-square rounded-2xl" />
      <Skeleton class="h-96 rounded-2xl" />
    </div>

    <Alert v-else-if="state === 'not_ready'" class="mx-auto max-w-xl p-6" data-testid="player-map-not-ready">
      <AlertDescription class="text-xl font-bold">{{ NOT_READY_MESSAGE }}</AlertDescription>
    </Alert>

    <Alert
      v-else-if="state === 'error'"
      variant="destructive"
      class="mx-auto max-w-xl p-4"
      data-testid="player-map-error"
    >
      <AlertDescription class="flex flex-wrap items-center gap-3 text-base">
        {{ error }}
        <Button variant="outline" @click="load"><RefreshCw aria-hidden="true" /> Opnieuw</Button>
      </AlertDescription>
    </Alert>

    <div v-else-if="playerMap" class="grid flex-1 gap-6 lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
      <div
        class="bg-card border-accent/60 relative overflow-hidden rounded-2xl border-2"
        data-testid="player-map-image"
      >
        <img
          v-if="mapSrc"
          :src="mapSrc"
          alt="Kaart van je erf in kleur, met je basis in het midden en de plekken met hun nummer"
          class="block h-auto w-full"
        />
        <p v-else class="text-muted-foreground p-6 text-lg">De tekening van de kaart laden lukte niet.</p>
        <div
          class="bg-card/90 border-accent absolute top-3 left-3 flex items-center gap-2 rounded-xl border-2 px-3 py-1.5 text-lg font-black"
          data-testid="player-map-base"
        >
          <span class="bg-accent size-3 rounded-full" aria-hidden="true" />
          {{ playerMap.base_label }}: in het midden
        </div>
      </div>

      <div class="flex flex-col gap-5">
        <div class="bg-card border-accent/60 rounded-2xl border-2 p-5 text-xl leading-relaxed">
          <strong>Dit is jouw erf.</strong> Overzij ligt op precies dezelfde plek. Kijk maar naar de beelden die de
          wachters sturen.
        </div>

        <div
          class="bg-card border-accent/60 flex flex-col gap-3 rounded-2xl border-2 p-4"
          data-testid="player-map-overzij"
        >
          <div class="text-muted-foreground text-lg font-extrabold">Laatste beeld uit Overzij</div>
          <div class="flex items-center gap-4">
            <div class="border-muted-foreground/60 h-24 w-36 shrink-0 overflow-hidden rounded-lg border-2">
              <img
                v-if="mapSrc"
                :src="mapSrc"
                alt=""
                class="size-full scale-150 object-cover"
                :style="{ filter: `grayscale(${1 - overzij / 100}) brightness(${0.75 + overzij / 400})` }"
                data-testid="player-map-overzij-image"
              />
            </div>
            <div class="text-lg leading-snug">
              <strong>{{ firstPlace?.name ?? 'Jouw erf' }}</strong
              ><br />
              <span class="text-muted-foreground" data-testid="player-map-overzij-text">{{ overzijText }}</span>
            </div>
          </div>
        </div>

        <section class="bg-card border-accent/60 flex flex-1 flex-col gap-3 rounded-2xl border-2 p-5">
          <h2 class="font-heading text-highlight text-xl font-black tracking-wide">Plekken</h2>
          <p v-if="playerMap.places.length === 0" class="text-muted-foreground text-lg">Nog geen plekken op je erf.</p>
          <ol v-else class="flex flex-col gap-2" data-testid="player-map-places">
            <li v-for="place in playerMap.places" :key="place.number" class="flex items-center gap-3 text-lg">
              <span
                class="bg-background text-foreground border-foreground flex size-8 shrink-0 items-center justify-center rounded-full border-2 text-base font-black"
                aria-hidden="true"
              >
                {{ place.number }}
              </span>
              <span>
                <strong>{{ place.name }}</strong>
                <span class="text-muted-foreground">
                  · {{ formatDistance(place.distance_m) }} {{ DIRECTION_WORDS[place.direction] }}</span
                >
              </span>
            </li>
          </ol>
        </section>
      </div>
    </div>
  </section>
</template>
