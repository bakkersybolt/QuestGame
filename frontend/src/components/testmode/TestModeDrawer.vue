<script setup lang="ts">
/**
 * Test mode (only in `npm run dev`, admin): a drawer next to the game that plays the communicator. It drives the
 * simulated communicator in the backend (`/api/v1/test-mode`, `backend/app/testmode/`), which talks to the broker
 * like a real one; the game reacts through its own stream, so what you see is what a real device would cause.
 *
 * Blocks: the communicator (create, link, on/off, start over), an outing outside (minutes, runs, speed), the
 * scenarios of the simulator, the log progress, and the raw messages to and from the test communicator.
 */
import { ArrowDownLeft, ArrowUpRight, FlaskConical, Power, PowerOff, RotateCcw, Trash2, X } from '@lucide/vue'
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { toast } from 'vue-sonner'

import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { apiErrorMessage } from '@/composables/useApiError'
import { useDeviceStream } from '@/composables/useDeviceStream'
import {
  clearTestLog,
  connectTestDevice,
  disconnectTestDevice,
  getTestScenarios,
  getTestStatus,
  linkTestDevice,
  playTestOuting,
  playTestScenario,
  prepareTestDevice,
  setTestSpeed,
} from '@/services/testMode'
import { useConsoleStore } from '@/stores/console'
import { usePlayerStore } from '@/stores/player'
import { useTestModeStore } from '@/stores/testMode'
import type { RawMessage } from '@/types/device'
import type { TestModeStatus, TestScenario } from '@/types/testMode'

const POLL_MS = 1500
const MAX_MESSAGES = 150

const testMode = useTestModeStore()
const consoleStore = useConsoleStore()
const playerStore = usePlayerStore()

const status = ref<TestModeStatus | null>(null)
const scenarios = ref<TestScenario[]>([])
const busy = ref(false)
const loadError = ref<string | null>(null)

const outdoorMinutes = ref(10)
const runs = ref(3)
const runSeconds = ref(22)
const place = ref<'outdoor' | 'doorstep'>('outdoor')
const scenarioName = ref('')
const scenarioStep = ref<number | null>(null)

const SPEEDS = [
  { value: 0, label: 'Direct' },
  { value: 60, label: 'Snel' },
  { value: 6, label: 'Traag' },
  { value: 1, label: 'Echt' },
] as const

async function refresh(): Promise<void> {
  try {
    status.value = await getTestStatus()
    loadError.value = null
  } catch (err) {
    loadError.value = apiErrorMessage(err, 'De test-modus is niet bereikbaar (draait de backend met DEBUG aan?).')
  }
}

/** Runs one action; the answer is the new state, an error becomes a toast. */
async function run(action: () => Promise<TestModeStatus | void>, done?: string): Promise<void> {
  busy.value = true
  try {
    const result = await action()
    if (result) status.value = result
    if (done) toast.success(done)
  } catch (err) {
    toast.error(apiErrorMessage(err, 'Dat lukte niet.'))
  } finally {
    busy.value = false
  }
}

async function startOver(): Promise<void> {
  if (!window.confirm('De speler begint opnieuw: wachters, energie, berichten en quests worden gewist.')) return
  await run(async () => {
    await playerStore.resetOnboarding()
    await consoleStore.load()
    return getTestStatus()
  }, 'Opnieuw begonnen')
}

const selectedScenario = computed(() => scenarios.value.find((s) => s.name === scenarioName.value) ?? null)

const connection = computed(() => {
  const s = status.value
  if (!s?.prepared) return { text: s?.exists ? 'Niet actief' : 'Bestaat nog niet', variant: 'outline' as const }
  if (s.connected) return { text: 'Online', variant: 'default' as const }
  if (s.connecting) return { text: 'Verbinden…', variant: 'secondary' as const }
  return { text: 'Offline', variant: 'destructive' as const }
})

/** Raw messages to and from the test communicator, newest first. */
const messages = ref<RawMessage[]>([])
useDeviceStream((event) => {
  if (event.type !== 'raw' || event.device_id !== status.value?.device_id) return
  messages.value = [event, ...messages.value].slice(0, MAX_MESSAGES)
})

function summary(message: RawMessage): string {
  const parsed = message.parsed
  if (parsed === null || typeof parsed !== 'object') return message.raw.slice(0, 80)
  const p = parsed as Record<string, unknown>
  switch (message.kind) {
    case 'status':
      return String(p.state)
    case 'mode':
      return String(p.mode)
    case 'log':
      return String(p.msg)
    case 'cmd':
      return String(p.name)
    case 'ack':
      return p.ok ? 'ok' : `fout: ${String(p.error)}`
    case 'log_chunk':
    case 'log_chunk_ack':
      return `${String(p.session_id)}/${String(p.seq)}`
    default:
      return message.raw.slice(0, 80)
  }
}

function time(at: string): string {
  return new Date(at).toLocaleTimeString('nl-NL')
}

let timer: ReturnType<typeof setInterval> | undefined
onMounted(async () => {
  await refresh()
  timer = setInterval(refresh, POLL_MS)
  try {
    scenarios.value = await getTestScenarios()
    scenarioName.value = scenarios.value[0]?.name ?? ''
  } catch {
    // shown through refresh()
  }
})
onBeforeUnmount(() => clearInterval(timer))
</script>

<template>
  <aside
    class="bg-card text-card-foreground flex max-h-screen w-full shrink-0 flex-col gap-4 overflow-y-auto border-l p-4 text-sm md:sticky md:top-0 md:w-96"
    aria-label="Test-modus"
    data-testid="test-mode-drawer"
  >
    <header class="flex items-center gap-2">
      <FlaskConical class="text-highlight size-5" aria-hidden="true" />
      <h2 class="font-heading flex-1 text-lg font-black tracking-wide">Test-modus</h2>
      <Button variant="ghost" size="icon-sm" aria-label="Test-modus sluiten" @click="testMode.setOpen(false)">
        <X />
      </Button>
    </header>

    <p v-if="loadError" class="text-destructive" role="alert">{{ loadError }}</p>

    <template v-else-if="status">
      <!-- The communicator -->
      <section class="flex flex-col gap-2 rounded-lg border p-3" data-testid="test-mode-device">
        <div class="flex items-center gap-2">
          <h3 class="flex-1 font-bold">Communicator</h3>
          <Badge :variant="connection.variant" data-testid="test-mode-connection">{{ connection.text }}</Badge>
        </div>
        <dl class="text-muted-foreground grid grid-cols-[auto_1fr] gap-x-3 gap-y-0.5">
          <dt>Id</dt>
          <dd class="text-foreground font-mono">{{ status.device_id }}</dd>
          <dt>Code</dt>
          <dd class="text-foreground font-mono">{{ status.login_code ?? '–' }}</dd>
          <dt>Gekoppeld</dt>
          <dd class="text-foreground">{{ status.linked ? 'ja' : 'nee' }}</dd>
          <dt>Kop (mode)</dt>
          <dd class="text-foreground">{{ status.mode ?? '–' }}</dd>
          <dt>Kompas</dt>
          <dd class="text-foreground">{{ status.compass_mode ?? '–' }}</dd>
        </dl>
        <p v-if="status.error" class="text-destructive">{{ status.error }}</p>
        <div class="flex flex-wrap gap-2">
          <Button
            v-if="!status.prepared"
            size="sm"
            :disabled="busy"
            data-testid="test-mode-prepare"
            @click="run(prepareTestDevice, 'Test-communicator staat aan')"
          >
            <Power /> Aanmaken en aanzetten
          </Button>
          <template v-else>
            <Button
              v-if="!status.connected && !status.connecting"
              size="sm"
              :disabled="busy"
              data-testid="test-mode-connect"
              @click="run(connectTestDevice)"
            >
              <Power /> Aanzetten
            </Button>
            <Button
              v-else
              size="sm"
              variant="secondary"
              :disabled="busy"
              data-testid="test-mode-disconnect"
              @click="run(disconnectTestDevice)"
            >
              <PowerOff /> Uitzetten
            </Button>
          </template>
          <Button
            v-if="!status.linked"
            size="sm"
            variant="outline"
            :disabled="busy"
            data-testid="test-mode-link"
            @click="run(linkTestDevice, 'Gekoppeld aan de speler')"
          >
            Koppelen aan speler
          </Button>
          <Button size="sm" variant="outline" :disabled="busy" data-testid="test-mode-reset" @click="startOver">
            <RotateCcw /> Opnieuw beginnen
          </Button>
        </div>
      </section>

      <!-- An outing outside -->
      <section class="flex flex-col gap-3 rounded-lg border p-3" data-testid="test-mode-outing">
        <h3 class="font-bold">Rondje buiten</h3>
        <div class="grid grid-cols-3 gap-2">
          <div class="flex flex-col gap-1">
            <Label for="tm-minutes">Min. buiten</Label>
            <Input id="tm-minutes" v-model.number="outdoorMinutes" type="number" min="1" max="120" />
          </div>
          <div class="flex flex-col gap-1">
            <Label for="tm-runs">Sprints</Label>
            <Input id="tm-runs" v-model.number="runs" type="number" min="0" max="30" />
          </div>
          <div class="flex flex-col gap-1">
            <Label for="tm-seconds">Sec. per sprint</Label>
            <Input id="tm-seconds" v-model.number="runSeconds" type="number" min="1" max="120" />
          </div>
        </div>
        <div class="flex gap-2" role="group" aria-label="Plek">
          <Button
            size="sm"
            :variant="place === 'outdoor' ? 'default' : 'outline'"
            :aria-pressed="place === 'outdoor'"
            @click="place = 'outdoor'"
          >
            Echt buiten
          </Button>
          <Button
            size="sm"
            :variant="place === 'doorstep' ? 'default' : 'outline'"
            :aria-pressed="place === 'doorstep'"
            @click="place = 'doorstep'"
          >
            Bij de deur
          </Button>
        </div>
        <div class="flex flex-col gap-1">
          <span class="text-muted-foreground">Snelheid van het log</span>
          <div class="flex flex-wrap gap-2" role="group" aria-label="Snelheid">
            <Button
              v-for="speed in SPEEDS"
              :key="speed.value"
              size="sm"
              :variant="status.speed === speed.value ? 'default' : 'outline'"
              :aria-pressed="status.speed === speed.value"
              :disabled="busy || !status.prepared"
              @click="run(() => setTestSpeed(speed.value))"
            >
              {{ speed.label }}
            </Button>
          </div>
        </div>
        <Button
          :disabled="busy || !status.prepared || status.playing"
          data-testid="test-mode-play-outing"
          @click="
            run(
              () =>
                playTestOuting({
                  outdoor_minutes: outdoorMinutes,
                  runs,
                  run_seconds: runSeconds,
                  place,
                }),
              status.connected ? 'Rondje wordt verstuurd' : 'Rondje gelogd: het gaat mee zodra je aanzet',
            )
          "
        >
          Rondje loggen
        </Button>
      </section>

      <!-- Scenarios of the simulator -->
      <section class="flex flex-col gap-2 rounded-lg border p-3" data-testid="test-mode-scenario">
        <h3 class="font-bold">Scenario</h3>
        <select
          v-model="scenarioName"
          class="border-input bg-background h-9 rounded-md border px-2"
          aria-label="Scenario"
          @change="scenarioStep = null"
        >
          <option v-for="scenario in scenarios" :key="scenario.name" :value="scenario.name">
            {{ scenario.name }} ({{ scenario.steps.length }} {{ scenario.steps.length === 1 ? 'stap' : 'stappen' }})
          </option>
        </select>
        <select
          v-if="selectedScenario && selectedScenario.steps.length > 1"
          v-model="scenarioStep"
          class="border-input bg-background h-9 rounded-md border px-2"
          aria-label="Stap"
        >
          <option :value="null">Alle stappen achter elkaar</option>
          <option v-for="(step, index) in selectedScenario.steps" :key="step.name" :value="index + 1">
            {{ index + 1 }}. {{ step.name }}
          </option>
        </select>
        <p v-if="selectedScenario" class="text-muted-foreground">
          {{
            scenarioStep
              ? selectedScenario.steps[scenarioStep - 1]?.description
              : selectedScenario.steps.map((s) => s.description).join(' → ')
          }}
        </p>
        <Button
          variant="secondary"
          :disabled="busy || !status.prepared || status.playing || !scenarioName"
          data-testid="test-mode-play-scenario"
          @click="run(() => playTestScenario(scenarioName, scenarioStep), 'Scenario gestart')"
        >
          Scenario spelen
        </Button>
      </section>

      <!-- Log progress -->
      <section class="flex flex-col gap-2 rounded-lg border p-3" data-testid="test-mode-log">
        <div class="flex items-center gap-2">
          <h3 class="flex-1 font-bold">Log</h3>
          <Badge v-if="status.playing" variant="secondary">bezig: {{ status.last_step }}</Badge>
        </div>
        <dl class="text-muted-foreground grid grid-cols-[auto_1fr] gap-x-3 gap-y-0.5">
          <dt>Nog te loggen</dt>
          <dd class="text-foreground">{{ status.unlogged }} stukken</dd>
          <dt>Onbevestigd</dt>
          <dd class="text-foreground">{{ status.pending }} stukken</dd>
          <dt>Verstuurd / bevestigd</dt>
          <dd class="text-foreground">{{ status.sent }} / {{ status.acked }}</dd>
          <dt>Spel</dt>
          <dd class="text-foreground">
            {{ consoleStore.status }}
            <template v-if="consoleStore.console">
              · energie {{ consoleStore.console.player.comm_energy }}%
              <template v-if="consoleStore.console.sync.receiving"> · log komt binnen</template>
            </template>
          </dd>
        </dl>
        <Button
          size="sm"
          variant="outline"
          :disabled="busy || (!status.playing && status.pending === 0 && status.unlogged === 0)"
          @click="run(clearTestLog, 'Log weggegooid')"
        >
          <Trash2 /> Log weggooien
        </Button>
      </section>

      <!-- Raw messages -->
      <section class="flex min-h-0 flex-col gap-2 rounded-lg border p-3" data-testid="test-mode-messages">
        <div class="flex items-center gap-2">
          <h3 class="flex-1 font-bold">Berichten</h3>
          <Button v-if="messages.length" size="sm" variant="ghost" @click="messages = []">Wissen</Button>
        </div>
        <p v-if="messages.length === 0" class="text-muted-foreground">Nog niets verstuurd of ontvangen.</p>
        <ol class="flex flex-col gap-1 font-mono text-xs">
          <li v-for="message in messages" :key="message.seq">
            <details>
              <summary class="flex cursor-pointer items-center gap-1.5">
                <ArrowUpRight
                  v-if="message.direction === 'in'"
                  class="text-highlight size-3.5 shrink-0"
                  aria-label="van de communicator"
                />
                <ArrowDownLeft v-else class="text-primary-ink size-3.5 shrink-0" aria-label="naar de communicator" />
                <span class="text-muted-foreground">{{ time(message.at) }}</span>
                <span class="font-bold">{{ message.kind ?? '?' }}</span>
                <span class="truncate">{{ summary(message) }}</span>
                <span v-if="!message.valid" class="text-destructive">✗</span>
              </summary>
              <pre class="bg-muted mt-1 overflow-x-auto rounded p-2 whitespace-pre-wrap">{{
                message.parsed ? JSON.stringify(message.parsed, null, 2) : message.raw
              }}</pre>
              <p v-if="message.error" class="text-destructive">{{ message.error }}</p>
            </details>
          </li>
        </ol>
      </section>
    </template>
  </aside>
</template>
