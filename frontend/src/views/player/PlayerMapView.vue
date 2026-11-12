<script setup lang="ts">
/**
 * #11 Kaart (`/kaart`): the yard of the player on the game map in color (`GET /play-area/map.svg`), the places with
 * distance and direction (`GET /player-map`, no address or coordinates), and the "Laatste beeld uit Overzij": the
 * same map, grey, with color that grows with the energy (`overzij_color` = `comm_energy`, 0–100).
 * 409 (no play area yet) → "De kaart is nog niet klaar."
 *
 * Panel style (sketch 4b): the map on an old monitor (beige case, curved glass, scanlines, flicker) with a green
 * status line; on the right the compass and the temperature (when the console is already in the store), a key with a
 * lamp per place (the chosen one shows its distance and direction on the status line), zoom in and out, and the key
 * "Overzij" that shows the same place as the grey image from Overzij.
 */
import { ArrowLeft, Minus, Plus, RefreshCw } from '@lucide/vue'
import { computed, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'

import MetalPlate from '@/components/player/MetalPlate.vue'
import MeterDial from '@/components/player/MeterDial.vue'
import PlayerTopBar from '@/components/player/PlayerTopBar.vue'
import { isDialKey, type DialKey } from '@/components/player/consoleDisplay'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { apiErrorMessage, apiErrorStatus } from '@/composables/useApiError'
import { formatDistance } from '@/lib/compass'
import { api } from '@/services/api'
import { getMapSvg } from '@/services/playArea'
import { useConsoleStore } from '@/stores/console'
import type { CompassDirection, Meter, PlayerMap } from '@/types'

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
const consoleStore = useConsoleStore()
/** Compass and temperature from the console, if #2 already loaded it (no extra request). */
const dials = computed(() =>
  (consoleStore.console?.meters ?? []).filter(
    (m): m is Meter & { key: DialKey } => isDialKey(m.key) && m.key !== 'battery',
  ),
)

const ZOOM_STEPS = [1, 1.5, 2] as const
const zoom = ref(0)
/** The key "Overzij": the monitor shows the grey image from Overzij instead of the yard. */
const showOverzij = ref(false)
const selectedNumber = ref<number | null>(null)
const selected = computed(() => playerMap.value?.places.find((p) => p.number === selectedNumber.value) ?? null)
const overzijFilter = computed(() => `grayscale(${1 - overzij.value / 100}) brightness(${0.75 + overzij.value / 400})`)
const statusLine = computed(() => {
  if (showOverzij.value) return `Overzij · ${overzijText.value}`
  const place = selected.value
  if (place) return `${place.name} · ${formatDistance(place.distance_m)} ${DIRECTION_WORDS[place.direction]}`
  return 'Dit is jouw erf.'
})

function select(number: number): void {
  selectedNumber.value = selectedNumber.value === number ? null : number
}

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
    class="panel-scene flex min-h-dvh w-full flex-col gap-5 p-4 lg:p-8"
  >
    <PlayerTopBar title="Kaart" subtitle="Wachtersnet">
      <template #start>
        <RouterLink :to="{ name: 'console' }" class="panel-key h-16 px-5 text-2xl" data-testid="player-map-back">
          <ArrowLeft class="size-7" :stroke-width="2.8" aria-hidden="true" />
          Terug
        </RouterLink>
      </template>
      <template v-if="playerMap" #display>
        <div class="panel-bezel p-1.5">
          <div class="panel-glass panel-screen-green px-3.5 py-1.5 text-xl uppercase sm:text-2xl">
            Erf · {{ playerMap.places.length }} {{ playerMap.places.length === 1 ? 'plek' : 'plekken' }}
          </div>
        </div>
      </template>
    </PlayerTopBar>

    <div v-if="state === 'loading'" class="grid flex-1 grid-cols-1 gap-5 lg:grid-cols-[minmax(0,1fr)_22rem]">
      <Skeleton class="aspect-square rounded-xl" />
      <Skeleton class="h-96 rounded-xl" />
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

    <div v-else-if="playerMap" class="grid flex-1 grid-cols-1 gap-5 lg:grid-cols-[minmax(0,1fr)_22rem]">
      <div class="panel-crt flex flex-col">
        <div class="panel-crt-bezel">
          <div class="panel-crt-glass panel-crt-flicker aspect-[4/3]" data-testid="player-map-image">
            <template v-if="mapSrc">
              <img
                :src="mapSrc"
                :alt="
                  showOverzij
                    ? 'Het laatste beeld uit Overzij: je erf, grauw'
                    : 'Kaart van je erf in kleur, met je basis in het midden en de plekken met hun nummer'
                "
                class="block size-full object-contain transition-transform duration-300 motion-reduce:transition-none"
                :style="{
                  transform: `scale(${ZOOM_STEPS[zoom]})`,
                  filter: showOverzij ? overzijFilter : 'saturate(0.85) contrast(1.05)',
                }"
                :data-testid="showOverzij ? 'player-map-overzij-image' : undefined"
              />
            </template>
            <p v-else class="panel-screen-green p-6 text-xl">De tekening van de kaart laden lukte niet.</p>
            <div
              class="panel-screen-green status absolute top-3 left-3 px-3 py-1 text-lg uppercase"
              data-testid="player-map-base"
            >
              ● {{ playerMap.base_label }}: in het midden
            </div>
            <p
              class="panel-screen-green status absolute inset-x-0 bottom-0 px-5 py-2 text-xl uppercase sm:text-2xl"
              aria-live="polite"
              data-testid="player-map-status"
            >
              &gt; {{ statusLine }}<span class="panel-cursor" aria-hidden="true">_</span>
            </p>
          </div>
        </div>
        <div class="flex min-h-16 items-center justify-between gap-4 px-2 py-3">
          <div class="flex items-center gap-3">
            <span class="panel-lamp panel-lamp-sm panel-lamp-green" aria-hidden="true" />
            <span class="panel-label panel-crt-ink text-base">Wachtersnet · model 05</span>
          </div>
          <div class="flex gap-4" aria-hidden="true">
            <span class="panel-crt-knob" />
            <span class="panel-crt-knob" />
          </div>
        </div>
      </div>

      <div class="flex flex-col gap-5">
        <MetalPlate v-if="dials.length" class="flex items-center justify-around gap-4 px-4 pt-5 pb-4">
          <MeterDial v-for="meter in dials" :key="meter.key" :meter="meter" :size="116" />
        </MetalPlate>

        <MetalPlate as="section" class="flex flex-1 flex-col gap-4 px-5 py-5" aria-labelledby="player-map-places-title">
          <h2 id="player-map-places-title" class="panel-label text-center text-xl">Plekken</h2>
          <p v-if="playerMap.places.length === 0" class="panel-label panel-label-muted text-center text-lg">
            Nog geen plekken op je erf.
          </p>
          <ol v-else class="flex flex-col gap-4" data-testid="player-map-places">
            <li v-for="place in playerMap.places" :key="place.number">
              <button
                type="button"
                class="panel-key h-16 w-full justify-start px-5 text-xl"
                :aria-pressed="selectedNumber === place.number"
                @click="select(place.number)"
              >
                <span
                  class="panel-lamp panel-lamp-sm"
                  :class="{ 'panel-lamp-green': selectedNumber === place.number }"
                  aria-hidden="true"
                />
                <span class="min-w-0 truncate">{{ place.number }}. {{ place.name }}</span>
                <span class="sr-only">
                  · {{ formatDistance(place.distance_m) }} {{ DIRECTION_WORDS[place.direction] }}</span
                >
              </button>
            </li>
          </ol>
        </MetalPlate>

        <MetalPlate screws="diagonal" class="flex items-center gap-4 px-5 py-5" data-testid="player-map-overzij">
          <button
            type="button"
            class="panel-key size-16 shrink-0 px-0"
            aria-label="Inzoomen"
            :disabled="zoom === ZOOM_STEPS.length - 1"
            @click="zoom++"
          >
            <Plus class="size-7" :stroke-width="3" aria-hidden="true" />
          </button>
          <button
            type="button"
            class="panel-key size-16 shrink-0 px-0"
            aria-label="Uitzoomen"
            :disabled="zoom === 0"
            @click="zoom--"
          >
            <Minus class="size-7" :stroke-width="3" aria-hidden="true" />
          </button>
          <button
            type="button"
            class="panel-key h-16 flex-1 text-xl"
            :aria-pressed="showOverzij"
            data-testid="player-map-overzij-key"
            @click="showOverzij = !showOverzij"
          >
            <span class="panel-lamp panel-lamp-sm" :class="{ 'panel-lamp-violet': showOverzij }" aria-hidden="true" />
            Overzij
            <span class="sr-only" data-testid="player-map-overzij-text">{{ overzijText }}</span>
          </button>
        </MetalPlate>
      </div>
    </div>
  </section>
</template>

<style scoped>
.status {
  background: rgb(4 14 7 / 0.82);
}
</style>
