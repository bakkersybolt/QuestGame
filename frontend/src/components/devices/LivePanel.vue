<script setup lang="ts">
/**
 * Tab Live of a device: start and stop the `live` command, a chart per measurement over the last 60 s, the real
 * message rate, and a ping that shows the last five delays. The parent passes every socket event to `handleEvent`.
 * Live data is only kept here, in memory, and never stored.
 */
import { Activity, Play, Radar, Square, WifiOff } from '@lucide/vue'
import { computed, onBeforeUnmount, ref, shallowRef, watch } from 'vue'

import LiveChart, { type LivePoint } from '@/components/devices/LiveChart.vue'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { useApiError } from '@/composables/useApiError'
import { listCommands, sendCommand } from '@/services/devices'
import type { DeviceEvent, Measurement } from '@/types/device'

const props = defineProps<{
  deviceId: string
  online: boolean
  /** False while the tab is hidden: the data keeps coming in, the charts are not drawn. */
  active: boolean
}>()

type AckEvent = Extract<DeviceEvent, { type: 'ack' }>

const DURATIONS = [30, 60, 120, 300] as const
const RATES = [1, 2, 5, 10] as const
/** Seconds shown in the chart; older messages are dropped. */
const WINDOW_S = 60
/** Hard cap on kept messages: 60 s at the highest rate (10 Hz). */
const MAX_SAMPLES = 600
/** Seconds over which the real rate is measured. */
const RATE_WINDOW_S = 5
const MAX_PINGS = 5
const BUSY_TEXT = 'De controller is bezig met bijwerken'

const METRICS = [
  { key: 'heap', label: 'Vrij geheugen (heap)', unit: 'KB', scale: 1 / 1024 },
  { key: 'psram_free', label: 'Vrij PSRAM', unit: 'KB', scale: 1 / 1024 },
  { key: 'rssi', label: 'Wifi-signaal (RSSI)', unit: 'dBm', scale: 1 },
  { key: 'chip_temp_c', label: 'Chiptemperatuur', unit: '°C', scale: 1 },
] as const

interface Sample {
  t: number
  data: Record<string, Measurement>
}

const { showError } = useApiError()

const seconds = ref<number>(60)
const rateHz = ref<number>(5)
const running = ref(false)
const remaining = ref(0)
const sending = ref<'start' | 'stop' | 'ping' | null>(null)
const liveError = ref<string | null>(null)
const pingError = ref<string | null>(null)
const samples = shallowRef<Sample[]>([])
const pings = ref<number[]>([])

let liveCommandId: string | null = null
let pingCommandId: string | null = null
let endsAt = 0
let stopTimer: ReturnType<typeof setTimeout> | undefined
let tickTimer: ReturnType<typeof setInterval> | undefined
/** Acks that arrived before the POST answered (the controller can be faster than the HTTP response). */
const earlyAcks = new Map<string, AckEvent>()

const latest = computed(() => samples.value[samples.value.length - 1]?.t ?? 0)

const series = computed(() =>
  METRICS.map((metric) => ({
    ...metric,
    points: samples.value.flatMap((s): LivePoint[] => {
      const value = s.data[metric.key]
      return typeof value === 'number' ? [{ t: s.t, v: value * metric.scale }] : []
    }),
  })),
)

/** Messages per second over the last few seconds, measured with the uptime of the controller. */
const realRate = computed<number | null>(() => {
  const recent = samples.value.filter((s) => s.t >= latest.value - RATE_WINDOW_S)
  if (recent.length < 2) return null
  const span = recent[recent.length - 1]!.t - recent[0]!.t
  return span > 0 ? (recent.length - 1) / span : null
})

function clearTimers(): void {
  clearTimeout(stopTimer)
  clearInterval(tickTimer)
  stopTimer = undefined
  tickTimer = undefined
}

function markStopped(): void {
  running.value = false
  remaining.value = 0
  clearTimers()
}

function markRunning(duration: number): void {
  clearTimers()
  running.value = true
  endsAt = Date.now() + duration * 1000
  remaining.value = duration
  // The controller stops by itself after `duration`; follow it here without waiting for a message.
  stopTimer = setTimeout(markStopped, duration * 1000)
  tickTimer = setInterval(() => {
    remaining.value = Math.max(0, Math.ceil((endsAt - Date.now()) / 1000))
  }, 1000)
}

function addSample(t: number, data: Record<string, Measurement>): void {
  const list = samples.value
  // A lower uptime means the controller restarted: start a new chart.
  const kept = list.length && t < list[list.length - 1]!.t ? [] : list.filter((s) => s.t >= t - WINDOW_S)
  kept.push({ t, data })
  samples.value = kept.length > MAX_SAMPLES ? kept.slice(-MAX_SAMPLES) : kept
}

function onLiveAck(event: AckEvent): void {
  if (event.ok) return
  markStopped()
  liveError.value =
    event.error === 'busy' ? BUSY_TEXT : `De controller weigerde live meekijken (${event.error ?? 'onbekende fout'}).`
}

async function onPingAck(event: AckEvent): Promise<void> {
  pingCommandId = null
  if (!event.ok) {
    pingError.value =
      event.error === 'busy' ? BUSY_TEXT : `De controller weigerde de ping (${event.error ?? 'onbekende fout'}).`
    sending.value = null
    return
  }
  try {
    const command = (await listCommands(props.deviceId)).find((c) => c.id === event.command_id)
    if (command?.latency_ms != null) pings.value = [command.latency_ms, ...pings.value].slice(0, MAX_PINGS)
  } catch (error) {
    showError(error, 'De vertraging kon niet worden opgehaald.')
  } finally {
    sending.value = null
  }
}

function handleAck(event: AckEvent): void {
  if (event.command_id === liveCommandId) onLiveAck(event)
  else if (event.command_id === pingCommandId) void onPingAck(event)
  else {
    earlyAcks.set(event.command_id, event)
    if (earlyAcks.size > 20) earlyAcks.delete(earlyAcks.keys().next().value!)
  }
}

/** Socket events of all devices; only those of this device count. */
function handleEvent(event: DeviceEvent): void {
  if (event.type === 'hello' || event.device_id !== props.deviceId) return
  if (event.type === 'live') addSample(event.uptime_ms / 1000, event.data)
  else if (event.type === 'ack') handleAck(event)
  else if (event.type === 'status' && event.state === 'offline') markStopped()
}

function takeEarlyAck(id: string): AckEvent | undefined {
  const ack = earlyAcks.get(id)
  earlyAcks.delete(id)
  return ack
}

const COMMAND_ERRORS = {
  422: 'Ongeldige instelling',
  503: 'De MQTT-broker is niet bereikbaar. Draait appcreator dev?',
}

async function start(): Promise<void> {
  sending.value = 'start'
  liveError.value = null
  try {
    const command = await sendCommand(props.deviceId, 'live', { seconds: seconds.value, rate_hz: rateHz.value })
    liveCommandId = command.id
    samples.value = []
    markRunning(seconds.value)
    const ack = takeEarlyAck(command.id)
    if (ack) onLiveAck(ack)
  } catch (error) {
    showError(error, 'Live meekijken kon niet worden gestart.', COMMAND_ERRORS)
  } finally {
    sending.value = null
  }
}

async function stop(): Promise<void> {
  sending.value = 'stop'
  try {
    const command = await sendCommand(props.deviceId, 'live', { seconds: 0 })
    liveCommandId = command.id
    markStopped()
  } catch (error) {
    showError(error, 'Live meekijken kon niet worden gestopt.', COMMAND_ERRORS)
  } finally {
    sending.value = null
  }
}

async function ping(): Promise<void> {
  sending.value = 'ping'
  pingError.value = null
  try {
    const command = await sendCommand(props.deviceId, 'ping', {})
    pingCommandId = command.id
    const ack = takeEarlyAck(command.id)
    if (ack) await onPingAck(ack)
  } catch (error) {
    showError(error, 'De ping kon niet worden verstuurd.', COMMAND_ERRORS)
    sending.value = null
  }
  // On success `sending` stays 'ping' until the ack is in (onPingAck resets it).
}

watch(
  () => props.online,
  (online) => {
    if (!online) {
      markStopped()
      if (sending.value === 'ping') sending.value = null
    }
  },
)

onBeforeUnmount(clearTimers)

function format(value: number, digits = 1): string {
  return value.toLocaleString('nl-NL', { maximumFractionDigits: digits, minimumFractionDigits: digits })
}

defineExpose({ handleEvent })
</script>

<template>
  <div class="flex flex-col gap-4" data-testid="live-panel" :data-live-state="running ? 'running' : 'stopped'">
    <Alert v-if="!online" data-testid="live-offline">
      <WifiOff aria-hidden="true" />
      <AlertDescription>De controller is niet verbonden</AlertDescription>
    </Alert>

    <section class="bg-card flex flex-col gap-4 rounded-xl border p-4">
      <div class="flex flex-wrap items-start gap-6">
        <fieldset class="flex flex-col gap-2" :disabled="!online || running">
          <legend class="text-muted-foreground mb-2 text-xs font-medium">Duur</legend>
          <div class="flex flex-wrap gap-1">
            <Button
              v-for="d in DURATIONS"
              :key="d"
              size="sm"
              :variant="seconds === d ? 'default' : 'outline'"
              :aria-pressed="seconds === d"
              :data-testid="`live-seconds-${d}`"
              @click="seconds = d"
            >
              {{ d }} s
            </Button>
          </div>
        </fieldset>
        <fieldset class="flex flex-col gap-2" :disabled="!online || running">
          <legend class="text-muted-foreground mb-2 text-xs font-medium">Frequentie</legend>
          <div class="flex flex-wrap gap-1">
            <Button
              v-for="r in RATES"
              :key="r"
              size="sm"
              :variant="rateHz === r ? 'default' : 'outline'"
              :aria-pressed="rateHz === r"
              :data-testid="`live-rate-${r}`"
              @click="rateHz = r"
            >
              {{ r }} Hz
            </Button>
          </div>
        </fieldset>
      </div>

      <div class="flex flex-wrap items-center gap-3">
        <Button v-if="!running" data-testid="live-start" :disabled="!online || sending !== null" @click="start">
          <Play aria-hidden="true" />
          Start
        </Button>
        <Button v-else variant="outline" data-testid="live-stop" :disabled="!online || sending !== null" @click="stop">
          <Square aria-hidden="true" />
          Stop
        </Button>
        <span class="text-muted-foreground text-sm" data-testid="live-remaining">
          <template v-if="running">Stopt vanzelf over {{ remaining }} s</template>
          <template v-else>Gestopt</template>
        </span>
        <span
          class="text-muted-foreground inline-flex items-center gap-1 text-sm"
          data-testid="live-rate"
          :data-rate="realRate ?? ''"
        >
          <Activity class="size-4" aria-hidden="true" />
          <template v-if="realRate !== null">{{ format(realRate) }} berichten per seconde</template>
          <template v-else>Nog geen berichten</template>
        </span>
      </div>

      <Alert v-if="liveError" variant="destructive" data-testid="live-error">
        <AlertDescription>{{ liveError }}</AlertDescription>
      </Alert>

      <div v-if="active" class="grid gap-3 sm:grid-cols-2">
        <LiveChart
          v-for="s in series"
          :key="s.key"
          :metric="s.key"
          :label="s.label"
          :unit="s.unit"
          :points="s.points"
          :latest="latest"
          :window="WINDOW_S"
        />
      </div>
    </section>

    <section class="bg-card flex flex-col gap-3 rounded-xl border p-4">
      <h2 class="text-lg font-semibold">Ping</h2>
      <p class="text-muted-foreground text-sm">
        Meet hoe lang een commando erover doet om bij de controller te komen en bevestigd te worden.
      </p>
      <div class="flex flex-wrap items-center gap-3">
        <Button variant="outline" data-testid="live-ping" :disabled="!online || sending !== null" @click="ping">
          <Radar aria-hidden="true" />
          Ping
        </Button>
        <ol v-if="pings.length" class="flex flex-wrap gap-2 text-sm" data-testid="live-pings">
          <li v-for="(ms, i) in pings" :key="i" class="bg-muted/50 rounded-lg px-2 py-1 tabular-nums">{{ ms }} ms</li>
        </ol>
        <span v-else class="text-muted-foreground text-sm">Nog geen ping gemeten.</span>
      </div>
      <Alert v-if="pingError" variant="destructive" data-testid="ping-error">
        <AlertDescription>{{ pingError }}</AlertDescription>
      </Alert>
    </section>
  </div>
</template>
