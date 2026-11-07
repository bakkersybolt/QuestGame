<script setup lang="ts">
/**
 * #2 Controlescherm (`/`): the console of the communicator for the player (and the admin, below the app header
 * bar). Everything comes from `GET /console` (store `console`); the WebSocket `/console/stream` only signals that
 * something changed, and then the store fetches again.
 *
 * States (`data-state`), in this order of precedence:
 * - `not_linked` (409, for the admin), `loading`, `error`;
 * - `first_contact`: an unread message `onboarding_first_contact` (sprint 6): the buddy flashes online, the video
 *   screen crackles, the half message appears and the action button "Verder opladen" marks it read;
 * - `receiving`: the log of an outing is coming in (`sync.receiving`): "Log komt binnen…";
 * - `fully_charged`: 100% and no quest: "Volledig opgeladen";
 * - `no_quest`;
 * - `partial`: a follow-up quest (`parent_quest_id`) whose alert is open: "Deels gehaald!" / "Nog 1 keer rennen!";
 * - `first_quest` (alert "Ik ga rennen!"), `waiting` (alert closed and the communicator out of reach),
 *   `charging` (a quest of the series after the first contact: the action button is "Verder opladen"),
 *   `on_the_way` (alert closed: "Neem je communicator mee naar buiten").
 */
import { BatteryFull, Map as MapIcon, RefreshCw, WifiLow, WifiOff, Wifi } from '@lucide/vue'
import { computed, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'

import ConsoleLamps from '@/components/player/ConsoleLamps.vue'
import ConsoleMessages from '@/components/player/ConsoleMessages.vue'
import ConsoleVideo from '@/components/player/ConsoleVideo.vue'
import ConsoleWaiting from '@/components/player/ConsoleWaiting.vue'
import EnergyGauge from '@/components/player/EnergyGauge.vue'
import GuardianAvatar from '@/components/player/GuardianAvatar.vue'
import MeterDial from '@/components/player/MeterDial.vue'
import PlayerTopBar from '@/components/player/PlayerTopBar.vue'
import QuestAlert from '@/components/player/QuestAlert.vue'
import { useFirstContact } from '@/components/player/useFirstContact'
import {
  CONNECTION_LABELS,
  FIRST_CONTACT_ENERGY,
  connectionLevel,
  energyPercent,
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
import type { Guardian, Meter, PlayerMessage } from '@/types'

/** Template keys of the first contact (`FIRST_CONTACT_TEMPLATE`, `FIRST_CONTACT_VIDEO_TEMPLATE` in the backend). */
const FIRST_CONTACT_TEMPLATE = 'onboarding_first_contact'
const FIRST_CONTACT_VIDEO_TEMPLATE = 'onboarding_first_contact_video'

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
const energy = computed(() => data.value?.player.comm_energy ?? 0)
const lowEnergy = computed(() => energy.value < FIRST_CONTACT_ENERGY)

/** A follow-up for what was missing of a partly done quest ("Nog 1 keer rennen!"). */
const followUp = computed(() => quest.value !== null && quest.value.parent_quest_id !== null)
/** A step of the series after the first contact (`series` is only filled while its quest is open). */
const series = computed(() => (quest.value !== null ? (data.value?.series ?? null) : null))

/**
 * The first contact is "new" as long as its message is unread: the animation plays on every load until the player
 * taps "Verder opladen", which marks the message (and the video call) read.
 */
const firstContactMessages = computed<PlayerMessage[]>(
  () =>
    data.value?.messages.filter(
      (m) => m.template_key === FIRST_CONTACT_TEMPLATE || m.template_key === FIRST_CONTACT_VIDEO_TEMPLATE,
    ) ?? [],
)
const firstContactNew = computed(() =>
  firstContactMessages.value.some((m) => m.template_key === FIRST_CONTACT_TEMPLATE && m.read_at === null),
)
const videoCall = computed(
  () => firstContactMessages.value.find((m) => m.template_key === FIRST_CONTACT_VIDEO_TEMPLATE) ?? null,
)
const { phase: contactPhase, flashOnline } = useFirstContact(firstContactNew)
const contactRevealed = computed(() => !firstContactNew.value || contactPhase.value === 'message')

const receiving = computed(() => data.value?.sync.receiving === true)
const waiting = computed(() => quest.value !== null && dismissed.value && data.value?.device.online === false)

const state = computed(() => {
  if (store.status === 'not_linked') return 'not_linked'
  if (!data.value) return store.status === 'error' ? 'error' : 'loading'
  if (firstContactNew.value) return 'first_contact'
  if (receiving.value) return 'receiving'
  if (data.value.fully_charged && !quest.value) return 'fully_charged'
  if (!quest.value) return 'no_quest'
  if (!dismissed.value) return followUp.value ? 'partial' : series.value ? 'charging' : 'first_quest'
  if (waiting.value) return 'waiting'
  return series.value ? 'charging' : 'on_the_way'
})

/** The alert stays closed during the first contact and while the log comes in, unless the player opened it. */
const alertOpen = computed(() => {
  if (quest.value === null || state.value === 'first_contact') return false
  if (reopened.value) return true
  return !dismissed.value && state.value !== 'receiving'
})

/** The newest message of the communicator itself goes with the first alert ("Communicatie-energie laag! …"). */
const communicatorMessage = computed(() => data.value?.messages.find((m) => m.guardian_element === null) ?? null)
const alertCopy = computed<{ title: string | null; text: string | null; message: PlayerMessage | null }>(() => {
  if (followUp.value) {
    return {
      title: 'Deels gehaald!',
      text: `Goed gedaan! Je communicator laadde op tot ${energyPercent(energy.value)}%. Er ontbreekt nog een stukje.`,
      message: null,
    }
  }
  if (series.value) {
    return {
      title: 'Verder opladen',
      text: `Laad je communicator verder op. Opdracht ${series.value.step} van ${series.value.total}.`,
      message: null,
    }
  }
  const message = communicatorMessage.value
  return { title: null, text: message?.text ?? null, message }
})

/** The guardians, with the buddy flashing online during the first contact. */
const guardians = computed<Guardian[]>(() => {
  const all = data.value?.guardians ?? []
  const buddy = data.value?.player.buddy_element
  if (!firstContactNew.value || contactPhase.value !== 'flash' || !buddy) return all
  return all.map((g) => (g.element === buddy ? { ...g, status: flashOnline.value ? 'online' : 'offline' } : g))
})

/** The first-contact messages appear only after the flash and the video call. */
const messages = computed(() => {
  const all = data.value?.messages ?? []
  if (contactRevealed.value) return all
  const hidden = new Set(firstContactMessages.value.map((m) => m.id))
  return all.filter((m) => !hidden.has(m.id))
})

const videoMode = computed<'idle' | 'call' | 'broken'>(() => {
  if (!firstContactNew.value) return 'idle'
  if (contactPhase.value === 'video') return 'call'
  return contactPhase.value === 'message' ? 'broken' : 'idle'
})
const videoText = computed(() => {
  if (videoCall.value) return videoCall.value.text
  const buddy = data.value?.guardians.find((g) => g.element === data.value?.player.buddy_element)
  return `Beeldoproep van ${buddy?.name ?? 'je maatje'}… verbinding verbroken`
})

const buddyName = computed(
  () => data.value?.guardians.find((g) => g.element === data.value?.player.buddy_element)?.name ?? 'Je maatje',
)

const marking = ref(false)

/** "Verder opladen" after the first contact: mark its messages read; then the next quest of the series opens. */
async function continueCharging(): Promise<void> {
  marking.value = true
  try {
    for (const message of firstContactMessages.value) {
      if (message.read_at === null) await store.markRead(message.id)
    }
  } catch (error) {
    showError(error, 'Het bericht bijwerken lukte niet.', { 404: MESSAGE_NOT_FOUND })
    void store.load()
  } finally {
    marking.value = false
  }
}

const connection = computed(() => (data.value ? connectionLevel(energy.value, data.value.device) : 'none'))
const ConnectionIcon = computed(() => ({ none: WifiOff, weak: WifiLow, good: Wifi })[connection.value])

const dials = computed(() => (data.value?.meters ?? []).filter((m): m is Meter & { key: DialKey } => isDialKey(m.key)))

async function go(): Promise<void> {
  const q = quest.value
  if (!q) return
  reopened.value = false
  closedHere.value = new Set([...closedHere.value, q.id])
  writeDismissed(q.id)
  const message = alertCopy.value.message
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
          <li v-for="guardian in guardians" :key="guardian.element">
            <GuardianAvatar :guardian="guardian" />
          </li>
        </ul>
      </section>

      <div class="flex min-w-0 flex-col gap-5">
        <ConsoleVideo :mode="videoMode" :text="videoText" />

        <div class="flex flex-wrap gap-3 pt-2 pr-2">
          <MeterDial v-for="meter in dials" :key="meter.key" :meter="meter" />
          <ConsoleLamps :meters="data.meters" class="min-w-64" />
        </div>

        <ConsoleMessages :messages="messages" :guardians="data.guardians" />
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
        <template v-if="state === 'first_contact'">
          <Button
            v-if="contactRevealed"
            size="lg"
            class="font-heading border-accent h-16 border-2 text-xl font-black tracking-wide whitespace-normal"
            :disabled="marking"
            data-testid="console-continue"
            @click="continueCharging"
          >
            Verder opladen
          </Button>
          <p v-else class="text-center text-lg leading-snug font-bold" role="status" data-testid="console-incoming">
            Er komt iets binnen…
          </p>
        </template>
        <ConsoleWaiting
          v-else-if="state === 'receiving'"
          receiving
          :last-seen-at="data.sync.last_chunk_at ?? data.device.last_seen_at"
        />
        <div
          v-else-if="state === 'fully_charged'"
          class="bg-card border-accent flex flex-col items-center gap-2 rounded-2xl border-2 p-4 text-center shadow-md"
          data-testid="console-fully-charged"
        >
          <BatteryFull class="text-highlight size-9" aria-hidden="true" />
          <p class="font-heading text-highlight text-xl font-black tracking-wide">Volledig opgeladen</p>
          <p class="text-base leading-snug">{{ buddyName }} hoort je nu goed. Lees het nieuwe bericht.</p>
        </div>
        <template v-else-if="quest && dismissed">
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
            {{ series ? 'Verder opladen' : 'Opdracht' }}
          </Button>
        </template>
      </div>

      <QuestAlert
        v-if="quest"
        :open="alertOpen"
        :quest="quest"
        :title="alertCopy.title"
        :text="alertCopy.text"
        :low-energy="lowEnergy"
        @go="go"
      />
    </div>
  </section>
</template>
