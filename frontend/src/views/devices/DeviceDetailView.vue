<script setup lang="ts">
/**
 * Apparaat: one device in tabs. Overzicht: what the controller is now, its link with the player (Koppeling), its
 * parts (Onderdelen), its latest
 * measurement, logs, commands and broker account. Live: live measurements and ping (`LivePanel`). Debug: the raw
 * MQTT messages per part (`DebugPanel`). The active tab is in the query (`?tab=live`, `?tab=debug`).
 */
import { ArrowLeft, Info, KeyRound, Send, Trash2 } from '@lucide/vue'
import { computed, onMounted, reactive, ref, useTemplateRef } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { toast } from 'vue-sonner'

import FormAlert from '@/components/common/FormAlert.vue'
import CredentialsPanel from '@/components/devices/CredentialsPanel.vue'
import DebugPanel from '@/components/devices/DebugPanel.vue'
import DeviceCompassCard, { type CompassLog, type CompassReading } from '@/components/devices/DeviceCompassCard.vue'
import DeviceComponentsCard from '@/components/devices/DeviceComponentsCard.vue'
import DeviceInfoCard from '@/components/devices/DeviceInfoCard.vue'
import DeviceLinkCard, { type DeviceLink } from '@/components/devices/DeviceLinkCard.vue'
import DeviceStatusBadge from '@/components/devices/DeviceStatusBadge.vue'
import LivePanel from '@/components/devices/LivePanel.vue'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { apiErrorMessage, useApiError } from '@/composables/useApiError'
import { useDeviceStream } from '@/composables/useDeviceStream'
import { timeAgo } from '@/lib/time'
import {
  deleteDevice,
  getContract,
  getDevice,
  listCommands,
  listTelemetry,
  rotateCredentials,
  sendCommand,
} from '@/services/devices'
import type {
  CommandArg,
  CompassState,
  Contract,
  Device,
  DeviceCommand,
  DeviceCredentials,
  DeviceEvent,
  LogLevel,
  Measurement,
  TelemetryPoint,
} from '@/types/device'

const MAX_LOGS = 100

const route = useRoute()
const router = useRouter()
const { showError } = useApiError()
const deviceId = computed(() => String(route.params.deviceId))

type Tab = 'overview' | 'live' | 'debug'
/** Tab from the query; a push per change, so back and forward in the browser switch tabs. */
const tab = computed<Tab>({
  get: () => (route.query.tab === 'live' || route.query.tab === 'debug' ? route.query.tab : 'overview'),
  set: (value) => {
    if (value === tab.value) return
    void router.push({ query: { ...route.query, tab: value === 'overview' ? undefined : value } })
  },
})
const livePanel = useTemplateRef<InstanceType<typeof LivePanel>>('livePanel')
const debugPanel = useTemplateRef<InstanceType<typeof DebugPanel>>('debugPanel')
/** Commands of the Live tab: their acks show there, not as a toast. */
const LIVE_COMMANDS = new Set(['live', 'ping'])

const device = ref<Device | null>(null)
const latest = ref<TelemetryPoint | null>(null)
/** Latest value per key for Onderdelen: telemetry, overwritten by live data (a few times per second during Live). */
const partData = ref<Record<string, Measurement>>({})
/** Heading and distance to the target for the block Kompas, from telemetry and live data. */
const compassReading = ref<CompassReading | null>(null)
/** The newest log line of the part `compass`: the block Kompas shows the outcome of calibrating and aligning. */
const compassLog = ref<CompassLog | null>(null)
const commands = ref<DeviceCommand[]>([])
const contract = ref<Contract | null>(null)
const logs = ref<{ at: string; level: LogLevel; msg: string }[]>([])
const loading = ref(true)
const loadError = ref<string | null>(null)
const credentials = ref<DeviceCredentials | null>(null)
const confirmDelete = ref(false)
/** A new password locks the controller out until it is set up again, so ask first. */
const confirmPassword = ref(false)
const busy = ref<string | null>(null)

/** Argument values per command, prefilled with the defaults of the contract. */
const commandArgs = reactive<Record<string, Record<string, number | string>>>({})

const COMMAND_STATUS: Record<DeviceCommand['status'], string> = {
  sent: 'Verstuurd',
  acked: 'Uitgevoerd',
  failed: 'Mislukt',
}

const LOG_CLASS: Record<LogLevel, string> = {
  debug: 'text-muted-foreground',
  info: '',
  warn: 'text-warning',
  error: 'text-destructive',
}

const COMPASS_KEYS = ['heading_deg', 'target_distance_m'] as const

function numberOrNull(value: Measurement | undefined): number | null {
  return typeof value === 'number' ? value : null
}

/**
 * Updates the compass reading from a message with `heading_deg` or `target_distance_m`; other messages leave it.
 * Telemetry carries all measurements, so a missing distance there means none (no target or no GPS fix); a live
 * message only overwrites what it carries.
 */
function updateCompassReading(data: Record<string, Measurement>, at: string, complete: boolean): void {
  if (!COMPASS_KEYS.some((key) => key in data)) return
  const previous = compassReading.value
  const pick = (key: (typeof COMPASS_KEYS)[number]) =>
    key in data || complete ? numberOrNull(data[key]) : (previous?.[key] ?? null)
  compassReading.value = { heading_deg: pick('heading_deg'), target_distance_m: pick('target_distance_m'), at }
}

/** A new stand or target from the block Kompas. */
function applyCompass(compass: CompassState): void {
  if (device.value) device.value.compass = compass
}

function argsOf(name: string): [string, CommandArg][] {
  return Object.entries(contract.value?.commands[name]?.properties ?? {})
}

async function load(): Promise<void> {
  try {
    const [d, telemetry, cmds, c] = await Promise.all([
      getDevice(deviceId.value),
      listTelemetry(deviceId.value, 1),
      listCommands(deviceId.value),
      getContract(),
    ])
    device.value = d
    latest.value = telemetry[0] ?? null
    partData.value = { ...(telemetry[0]?.data ?? {}) }
    if (telemetry[0]) updateCompassReading(telemetry[0].data, telemetry[0].received_at, true)
    commands.value = cmds
    contract.value = c
    for (const name of Object.keys(c.commands)) {
      commandArgs[name] = Object.fromEntries(
        argsOf(name).map(([arg, spec]) => [arg, spec.default ?? spec.enum?.[0] ?? 0]),
      )
    }
  } catch (error) {
    loadError.value = apiErrorMessage(error, 'Dit apparaat kon niet worden geladen.')
  } finally {
    loading.value = false
  }
}

function onEvent(event: DeviceEvent): void {
  if (event.type === 'hello' || event.device_id !== deviceId.value) return
  const d = device.value
  if (!d) return
  livePanel.value?.handleEvent(event)
  debugPanel.value?.handleEvent(event)
  switch (event.type) {
    case 'telemetry':
      latest.value = { received_at: event.at, uptime_ms: event.uptime_ms, data: event.data }
      partData.value = { ...partData.value, ...event.data }
      updateCompassReading(event.data, event.at, true)
      d.online = true
      d.last_seen_at = event.at
      break
    case 'status':
      d.online = event.state === 'online'
      if (d.online) d.last_seen_at = event.at
      break
    case 'info':
      d.firmware = event.firmware
      d.board = event.board
      // Older firmware leaves them out: keep what we knew.
      if (event.ip !== undefined) d.ip = event.ip
      if (event.reset_reason !== undefined) d.reset_reason = event.reset_reason
      break
    case 'components':
      d.components = event.components
      d.components_at = event.at
      break
    case 'live':
      partData.value = { ...partData.value, ...event.data }
      updateCompassReading(event.data, event.at, false)
      d.online = true
      d.last_seen_at = event.at
      break
    case 'log':
      logs.value = [{ at: event.at, level: event.level, msg: event.msg }, ...logs.value].slice(0, MAX_LOGS)
      if (event.component === 'compass') compassLog.value = { at: event.at, level: event.level, msg: event.msg }
      break
    case 'ack': {
      const command = commands.value.find((c) => c.id === event.command_id)
      if (command) {
        command.status = event.ok ? 'acked' : 'failed'
        command.error = event.error
        command.acked_at = event.at
      }
      if (LIVE_COMMANDS.has(event.name)) break
      if (event.ok) toast.success(`${d.name} heeft ‘${event.name}’ uitgevoerd.`)
      else toast.error(`${d.name} weigerde ‘${event.name}’ (${event.error ?? 'onbekende fout'}).`)
      break
    }
  }
}

const { connected, brokerConnected } = useDeviceStream(onEvent)

/** Sends a command with the arguments of the form on Overzicht, or with `args` (from the Debug tab). */
async function send(name: string, args?: Record<string, unknown>): Promise<void> {
  busy.value = name
  try {
    const command = await sendCommand(deviceId.value, name, args ?? { ...commandArgs[name] })
    commands.value = [command, ...commands.value].slice(0, 20)
  } catch (error) {
    showError(error, `Het commando ‘${name}’ kon niet worden verstuurd.`, {
      503: 'De MQTT-broker is niet bereikbaar. Draait appcreator dev?',
    })
  } finally {
    busy.value = null
  }
}

async function newPassword(): Promise<void> {
  confirmPassword.value = false
  busy.value = 'credentials'
  try {
    credentials.value = await rotateCredentials(deviceId.value)
  } catch (error) {
    showError(error, 'Er kon geen nieuw wachtwoord worden gemaakt.')
  } finally {
    busy.value = null
  }
}

async function remove(): Promise<void> {
  busy.value = 'delete'
  try {
    await deleteDevice(deviceId.value)
    toast.success(`Apparaat ‘${device.value?.name}’ verwijderd.`)
    await router.push({ name: 'devices' })
  } catch (error) {
    showError(error, 'Het apparaat kon niet worden verwijderd.')
  } finally {
    busy.value = null
  }
}

/** A new code, an unlink: keep the rest of the device (live data keeps coming in). */
function applyLink(link: DeviceLink): void {
  if (device.value) Object.assign(device.value, link)
}

function formatValue(value: unknown): string {
  return typeof value === 'number' ? value.toLocaleString('nl-NL') : String(value)
}

function formatTime(iso: string): string {
  return new Date(iso).toLocaleTimeString('nl-NL')
}

onMounted(load)
</script>

<template>
  <!-- data-socket-status: tests wait for 'open' instead of fixed delays -->
  <div class="mx-auto flex max-w-4xl flex-col gap-6 py-2" :data-socket-status="connected ? 'open' : 'closed'">
    <RouterLink :to="{ name: 'devices' }" class="text-muted-foreground inline-flex items-center gap-1 text-sm">
      <ArrowLeft class="size-4" aria-hidden="true" />
      Apparaten
    </RouterLink>

    <p v-if="loading" class="text-muted-foreground">Apparaat laden…</p>
    <FormAlert v-else-if="loadError || !device" data-testid="load-error">{{ loadError }}</FormAlert>

    <template v-else>
      <header class="flex flex-wrap items-center justify-between gap-3">
        <div class="flex min-w-0 flex-col gap-1">
          <h1 class="truncate text-2xl font-bold">{{ device.name }}</h1>
          <p class="text-muted-foreground text-sm">
            {{ device.device_id }} · laatst gezien {{ timeAgo(device.last_seen_at) }}
            <template v-if="device.firmware"> · firmware {{ device.firmware }} ({{ device.board }})</template>
          </p>
        </div>
        <div class="flex items-center gap-3">
          <RouterLink
            :to="{ name: 'outings', query: { device: device.device_id } }"
            class="text-primary-ink text-sm font-semibold underline-offset-4 hover:underline"
            data-testid="device-outings-link"
          >
            Rondjes van dit apparaat
          </RouterLink>
          <DeviceStatusBadge :online="device.online" />
        </div>
      </header>

      <Alert v-if="!brokerConnected">
        <Info aria-hidden="true" />
        <AlertTitle>Geen verbinding met de MQTT-broker</AlertTitle>
        <AlertDescription>Metingen en commando's komen nu niet door. Draait `appcreator dev`?</AlertDescription>
      </Alert>

      <CredentialsPanel v-if="credentials" :credentials="credentials" @close="credentials = null" />

      <!-- Keep both tabs mounted: live data keeps coming in while Overzicht is open. -->
      <Tabs v-model="tab" :unmount-on-hide="false" class="gap-4">
        <TabsList>
          <TabsTrigger value="overview" data-testid="tab-overview">Overzicht</TabsTrigger>
          <TabsTrigger value="live" data-testid="tab-live">Live</TabsTrigger>
          <TabsTrigger value="debug" data-testid="tab-debug">Debug</TabsTrigger>
        </TabsList>

        <TabsContent value="overview" class="flex flex-col gap-6" data-testid="tab-content-overview">
          <DeviceInfoCard :device="device" />

          <DeviceLinkCard :device="device" @updated="applyLink" />

          <DeviceCompassCard
            :device="device"
            :reading="compassReading"
            :compass-log="compassLog"
            :busy="busy !== null"
            @updated="applyCompass"
            @command="send"
          />

          <DeviceComponentsCard
            :components="device.components"
            :components-at="device.components_at"
            :data="partData"
            :online="device.online"
            :busy="busy !== null"
            @test="send"
          />

          <div class="grid gap-6 md:grid-cols-2">
            <section class="bg-card flex flex-col gap-3 rounded-xl border p-4" data-testid="telemetry">
              <h2 class="text-lg font-semibold">Laatste meting</h2>
              <p v-if="!latest" class="text-muted-foreground text-sm">Nog geen metingen ontvangen.</p>
              <template v-else>
                <dl class="grid grid-cols-2 gap-2">
                  <div v-for="(value, key) in latest.data" :key="key" class="bg-muted/50 rounded-lg p-2">
                    <dt class="text-muted-foreground text-xs">{{ key }}</dt>
                    <dd class="text-lg font-semibold" :data-testid="`measurement-${key}`">{{ formatValue(value) }}</dd>
                  </div>
                </dl>
                <p class="text-muted-foreground text-xs">Ontvangen om {{ formatTime(latest.received_at) }}</p>
              </template>
            </section>

            <section class="bg-card flex flex-col gap-3 rounded-xl border p-4">
              <h2 class="text-lg font-semibold">Commando's</h2>
              <div v-for="(_, name) in contract?.commands ?? {}" :key="name" class="flex flex-wrap items-end gap-2">
                <div
                  v-for="[arg, spec] in argsOf(String(name))"
                  :key="arg"
                  :class="['flex flex-col gap-1', spec.enum ? 'w-32' : 'w-24']"
                >
                  <Label :for="`arg-${name}-${arg}`">{{ spec.title ?? arg }}</Label>
                  <select
                    v-if="spec.enum"
                    :id="`arg-${name}-${arg}`"
                    v-model="commandArgs[String(name)]![arg]"
                    class="bg-background h-9 rounded-md border px-2 text-sm"
                  >
                    <option v-for="option in spec.enum" :key="option" :value="option">{{ option }}</option>
                  </select>
                  <Input
                    v-else
                    :id="`arg-${name}-${arg}`"
                    v-model.number="commandArgs[String(name)]![arg]"
                    type="number"
                    :min="spec.minimum"
                    :max="spec.maximum"
                  />
                </div>
                <Button :data-testid="`command-${name}`" :disabled="busy !== null" @click="send(String(name))">
                  <Send aria-hidden="true" />
                  {{ name }}
                </Button>
              </div>
              <ul v-if="commands.length" class="flex flex-col gap-1 text-sm">
                <li v-for="command in commands.slice(0, 5)" :key="command.id" class="flex justify-between gap-2">
                  <span>{{ command.name }} · {{ formatTime(command.created_at) }}</span>
                  <span
                    :data-testid="`command-status-${command.id}`"
                    :class="{
                      'text-success': command.status === 'acked',
                      'text-destructive': command.status === 'failed',
                      'text-muted-foreground': command.status === 'sent',
                    }"
                  >
                    {{ COMMAND_STATUS[command.status] }}<template v-if="command.error"> ({{ command.error }})</template>
                  </span>
                </li>
              </ul>
            </section>
          </div>

          <section class="bg-card flex flex-col gap-3 rounded-xl border p-4">
            <h2 class="text-lg font-semibold">Live logs</h2>
            <p v-if="logs.length === 0" class="text-muted-foreground text-sm">
              Nog geen logs sinds je dit scherm opende.
            </p>
            <ol v-else class="flex max-h-80 flex-col gap-0.5 overflow-y-auto font-mono text-xs" data-testid="logs">
              <li v-for="(log, i) in logs" :key="i" :class="LOG_CLASS[log.level]">
                <span class="text-muted-foreground">{{ formatTime(log.at) }}</span> {{ log.level.toUpperCase() }}
                {{ log.msg }}
              </li>
            </ol>
          </section>

          <section class="bg-card flex flex-col gap-3 rounded-xl border p-4">
            <h2 class="text-lg font-semibold">Beheer</h2>
            <div class="flex flex-wrap gap-2">
              <Button
                variant="outline"
                data-testid="new-password"
                :disabled="busy !== null"
                @click="confirmPassword = true"
              >
                <KeyRound aria-hidden="true" />
                Nieuw wachtwoord
              </Button>
              <Button
                v-if="!confirmDelete"
                variant="destructive"
                :disabled="busy !== null"
                @click="confirmDelete = true"
              >
                <Trash2 aria-hidden="true" />
                Verwijderen
              </Button>
              <template v-else>
                <Button variant="destructive" data-testid="confirm-delete" :disabled="busy !== null" @click="remove">
                  Ja, verwijder {{ device.name }}
                </Button>
                <Button variant="ghost" @click="confirmDelete = false">Annuleren</Button>
              </template>
            </div>
            <p class="text-muted-foreground text-sm">
              Een nieuw wachtwoord werkt direct; het oude niet meer. Stel het apparaat daarna opnieuw in.
            </p>
            <AlertDialog v-model:open="confirmPassword">
              <AlertDialogContent data-testid="new-password-dialog">
                <AlertDialogHeader>
                  <AlertDialogTitle>Nieuw wachtwoord maken?</AlertDialogTitle>
                  <AlertDialogDescription>
                    Het huidige wachtwoord werkt meteen niet meer. De controller gaat offline tot je hem opnieuw instelt
                    via USB met <code class="font-mono">tools/provision_device.py</code>.
                  </AlertDialogDescription>
                </AlertDialogHeader>
                <AlertDialogFooter>
                  <AlertDialogCancel data-testid="new-password-cancel">Annuleren</AlertDialogCancel>
                  <AlertDialogAction data-testid="new-password-confirm" @click="newPassword">
                    Nieuw wachtwoord maken
                  </AlertDialogAction>
                </AlertDialogFooter>
              </AlertDialogContent>
            </AlertDialog>
          </section>
        </TabsContent>

        <TabsContent value="live" data-testid="tab-content-live">
          <LivePanel ref="livePanel" :device-id="device.device_id" :online="device.online" :active="tab === 'live'" />
        </TabsContent>

        <TabsContent value="debug" data-testid="tab-content-debug">
          <DebugPanel
            ref="debugPanel"
            :device-id="device.device_id"
            :components="device.components"
            :online="device.online"
            :busy="busy !== null"
            @test="send"
            @command="send"
          />
        </TabsContent>
      </Tabs>
    </template>
  </div>
</template>
