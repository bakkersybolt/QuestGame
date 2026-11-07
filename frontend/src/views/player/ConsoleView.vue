<script setup lang="ts">
/**
 * #2 Controlescherm (`/`): the console of the communicator for the player (and the admin, below the app header
 * bar). Everything comes from `GET /console` (store `console`); the WebSocket `/console/stream` only signals that
 * something changed, and then the store fetches again.
 *
 * States (`data-state`): `first_quest` (alert "Ik ga rennen!"), `on_the_way` (alert closed: "Neem je communicator
 * mee naar buiten"), `waiting` (alert closed and the communicator out of reach: "Wachten op de communicator…"),
 * `no_quest`, `not_linked` (409, for the admin), `loading` and `error`.
 */
import { Map as MapIcon, RefreshCw, VideoOff, WifiLow, WifiOff, Wifi } from '@lucide/vue'
import { computed, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'

import ConsoleLamps from '@/components/player/ConsoleLamps.vue'
import ConsoleMessages from '@/components/player/ConsoleMessages.vue'
import ConsoleWaiting from '@/components/player/ConsoleWaiting.vue'
import EnergyGauge from '@/components/player/EnergyGauge.vue'
import GuardianAvatar from '@/components/player/GuardianAvatar.vue'
import MeterDial from '@/components/player/MeterDial.vue'
import PlayerTopBar from '@/components/player/PlayerTopBar.vue'
import QuestAlert from '@/components/player/QuestAlert.vue'
import {
  CONNECTION_LABELS,
  FIRST_CONTACT_ENERGY,
  connectionLevel,
  isDialKey,
  type DialKey,
} from '@/components/player/consoleDisplay'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { useApiError } from '@/composables/useApiError'
import { useConsoleStream } from '@/composables/useConsoleStream'
import { MESSAGE_NOT_FOUND, NOT_LINKED_MESSAGE, useConsoleStore } from '@/stores/console'
import { useAuthStore } from '@/stores/auth'
import type { Meter } from '@/types'

const store = useConsoleStore()
const auth = useAuthStore()
const { showError } = useApiError()
const { status: socketStatus } = useConsoleStream(() => void store.load())

onMounted(() => void store.load())

/** localStorage key per quest: "Ik ga rennen!" was pressed, so the alert stays closed for that quest. */
type DismissKey = `questgame-quest-alert-${number}`
function dismissKey(questId: number): DismissKey {
  return `questgame-quest-alert-${questId}`
}

function readDismissed(questId: number): boolean {
  try {
    return window.localStorage.getItem(dismissKey(questId)) === 'closed'
  } catch {
    return false
  }
}

function writeDismissed(questId: number): void {
  try {
    window.localStorage.setItem(dismissKey(questId), 'closed')
  } catch {
    // Storage blocked (private window): the alert closes for now and may come back after a reload.
  }
}

/** Quests closed in this session, also when localStorage is not available. */
const closedHere = ref(new Set<number>())
/** The action button opened the alert again. */
const reopened = ref(false)

const data = computed(() => store.console)
const quest = computed(() => (data.value?.quest?.status === 'open' ? data.value.quest : null))
const dismissed = computed(() => {
  const q = quest.value
  return q !== null && (closedHere.value.has(q.id) || readDismissed(q.id))
})
const alertOpen = computed(() => quest.value !== null && (!dismissed.value || reopened.value))

/** The newest message of the communicator itself goes with the alert ("Communicatie-energie laag! …"). */
const alertMessage = computed(() => data.value?.messages.find((m) => m.guardian_element === null) ?? null)
const energy = computed(() => data.value?.player.comm_energy ?? 0)
const lowEnergy = computed(() => energy.value < FIRST_CONTACT_ENERGY)

const waiting = computed(() => quest.value !== null && dismissed.value && data.value?.device.online === false)

const state = computed(() => {
  if (store.status === 'not_linked') return 'not_linked'
  if (!data.value) return store.status === 'error' ? 'error' : 'loading'
  if (!quest.value) return 'no_quest'
  if (!dismissed.value) return 'first_quest'
  return waiting.value ? 'waiting' : 'on_the_way'
})

const connection = computed(() => (data.value ? connectionLevel(energy.value, data.value.device) : 'none'))
const ConnectionIcon = computed(() => ({ none: WifiOff, weak: WifiLow, good: Wifi })[connection.value])

const dials = computed(() => (data.value?.meters ?? []).filter((m): m is Meter & { key: DialKey } => isDialKey(m.key)))

async function go(): Promise<void> {
  const q = quest.value
  if (!q) return
  reopened.value = false
  closedHere.value = new Set([...closedHere.value, q.id])
  writeDismissed(q.id)
  const message = alertMessage.value
  if (message && message.read_at === null) {
    try {
      await store.markRead(message.id)
    } catch (error) {
      showError(error, 'Het bericht bijwerken lukte niet.', { 404: MESSAGE_NOT_FOUND })
    }
  }
}
</script>

<template>
  <section
    data-testid="console-view"
    :data-state="state"
    :data-socket-status="socketStatus"
    class="bg-background text-foreground flex w-full flex-col gap-6 p-4 lg:p-8"
  >
    <PlayerTopBar title="Wachtersnet" :rank="data?.rank">
      <template #start>
        <div
          v-if="data"
          class="bg-card border-accent/60 flex items-center gap-3 rounded-full border-2 px-4 py-2 text-lg font-extrabold"
          :data-connection="connection"
          data-testid="console-connection"
        >
          <component
            :is="ConnectionIcon"
            :class="connection === 'good' ? 'text-highlight' : 'text-muted-foreground'"
            class="size-6"
            aria-hidden="true"
          />
          <span>{{ CONNECTION_LABELS[connection] }}</span>
        </div>
      </template>
    </PlayerTopBar>

    <div v-if="state === 'loading'" class="grid flex-1 gap-6 lg:grid-cols-[14rem_minmax(0,1fr)_12rem]">
      <Skeleton class="h-96 rounded-2xl" />
      <Skeleton class="h-96 rounded-2xl" />
      <Skeleton class="h-96 rounded-2xl" />
    </div>

    <Alert v-else-if="state === 'error'" variant="destructive" class="mx-auto max-w-xl p-4" data-testid="console-error">
      <AlertDescription class="flex flex-wrap items-center gap-3 text-base">
        {{ store.error }}
        <Button variant="outline" @click="store.load()"><RefreshCw aria-hidden="true" /> Opnieuw</Button>
      </AlertDescription>
    </Alert>

    <Alert v-else-if="state === 'not_linked'" class="mx-auto max-w-xl p-6" data-testid="console-not-linked">
      <AlertTitle class="font-heading text-highlight text-2xl font-black tracking-wide">
        {{ NOT_LINKED_MESSAGE }}
      </AlertTitle>
      <AlertDescription class="flex flex-col gap-3 text-base">
        <p>
          Kies bij een communicator een code van 4 cijfers en log daarna in met de QR-code op de communicator. Dan
          verschijnt hier het controlescherm.
        </p>
        <RouterLink
          v-if="auth.role !== 'player'"
          :to="{ name: 'devices' }"
          class="text-primary-ink font-bold underline-offset-4 hover:underline"
        >
          Naar Apparaten
        </RouterLink>
      </AlertDescription>
    </Alert>

    <div v-else-if="data" class="grid flex-1 gap-6 lg:grid-cols-[14rem_minmax(0,1fr)_12rem]">
      <section
        class="bg-card border-accent/60 flex flex-col gap-4 rounded-2xl border-2 p-4"
        aria-labelledby="console-guardians"
      >
        <h2 id="console-guardians" class="font-heading text-highlight text-xl font-black tracking-wide">Wachters</h2>
        <ul class="grid grid-cols-2 gap-4 lg:grid-cols-1">
          <li v-for="guardian in data.guardians" :key="guardian.element">
            <GuardianAvatar :guardian="guardian" />
          </li>
        </ul>
      </section>

      <div class="flex min-w-0 flex-col gap-5">
        <div
          class="bg-background border-accent/60 relative h-52 shrink-0 overflow-hidden rounded-2xl border-2"
          data-testid="console-video"
        >
          <svg class="absolute inset-0 size-full opacity-30" aria-hidden="true">
            <filter id="console-noise">
              <feTurbulence type="fractalNoise" baseFrequency="1.2" numOctaves="2" seed="4" />
              <feColorMatrix type="saturate" values="0" />
            </filter>
            <rect width="100%" height="100%" filter="url(#console-noise)" />
          </svg>
          <div class="absolute inset-0 flex flex-col items-center justify-center gap-2">
            <VideoOff class="text-muted-foreground size-12" aria-hidden="true" />
            <p class="text-muted-foreground text-xl font-extrabold">Geen beeld</p>
          </div>
          <p class="text-muted-foreground absolute top-3 left-4 text-base font-extrabold">Beeldbericht</p>
        </div>

        <div class="flex flex-wrap gap-3 pt-2 pr-2">
          <MeterDial v-for="meter in dials" :key="meter.key" :meter="meter" />
          <ConsoleLamps :meters="data.meters" class="min-w-64" />
        </div>

        <ConsoleMessages :messages="data.messages" :guardians="data.guardians" />
      </div>

      <div class="flex flex-col gap-5">
        <EnergyGauge :energy="energy" class="min-h-80 flex-1" />
        <RouterLink
          :to="{ name: 'player-map' }"
          class="bg-card border-accent/60 hover:bg-muted font-heading flex h-20 items-center justify-center gap-3 rounded-xl border-2 text-2xl font-black tracking-wide shadow-md"
          data-testid="console-map-link"
        >
          <MapIcon class="text-highlight size-7" aria-hidden="true" />
          Kaart
        </RouterLink>
        <template v-if="quest && dismissed">
          <ConsoleWaiting v-if="waiting" :last-seen-at="data.device.last_seen_at" />
          <p v-else class="text-center text-lg leading-snug font-bold" data-testid="console-on-the-way">
            Neem je communicator mee naar buiten
          </p>
          <Button
            size="lg"
            class="font-heading border-accent h-16 border-2 text-xl font-black tracking-wide whitespace-normal"
            data-testid="console-quest-button"
            @click="reopened = true"
          >
            Opdracht
          </Button>
        </template>
      </div>

      <QuestAlert
        v-if="quest"
        :open="alertOpen"
        :quest="quest"
        :text="alertMessage?.text ?? null"
        :low-energy="lowEnergy"
        @go="go"
      />
    </div>
  </section>
</template>
