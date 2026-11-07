<script setup lang="ts">
/**
 * Debug: per part of the controller, which MQTT messages went to and from it, raw and parsed. The messages come
 * from the journal of the backend (the last 2000 per device, in memory) and then live as `raw` events, which the
 * parent passes to `handleEvent`. Messages the contract rejects are kept and shown in red with the reason.
 */
import { ArrowDownLeft, ArrowUpRight, Copy, Download, Lightbulb, Pause, Play, Satellite, Volume2 } from '@lucide/vue'
import { computed, onMounted, ref, shallowRef, triggerRef } from 'vue'
import { toast } from 'vue-sonner'

import DiagCard from '@/components/devices/DiagCard.vue'
import Sparkline from '@/components/devices/Sparkline.vue'
import { Button } from '@/components/ui/button'
import { apiErrorMessage } from '@/composables/useApiError'
import { PARTS, summarize, tagMessages, type TestCommand } from '@/lib/deviceParts'
import { diagSamples, hasDiag } from '@/lib/diag'
import { listMessages, listTelemetry } from '@/services/devices'
import { COMPONENT_IDS, type ComponentId, type Components, type DeviceEvent, type RawMessage } from '@/types/device'

const props = defineProps<{
  deviceId: string
  components: Components | null | undefined
  online: boolean
  busy: boolean
}>()

const emit = defineEmits<{
  test: [command: TestCommand]
  command: [name: string, args: Record<string, unknown>]
}>()

const MAX_MESSAGES = 2000
const MAX_HISTORY = 120
const PAGE = 200

type Selection = ComponentId | 'all'
type DirectionFilter = 'all' | 'in' | 'out'

/** Oldest first; a shallowRef with triggerRef, so 10 live messages per second stay cheap. */
const messages = shallowRef<RawMessage[]>([])
/** Messages that came in while paused; added on resume. */
const waiting = shallowRef<RawMessage[]>([])
/** Course of every numeric measurement: telemetry from the database, then telemetry and live as they arrive. */
const history = shallowRef<Record<string, number[]>>({})

const loading = ref(true)
const loadError = ref<string | null>(null)
const paused = ref(false)
const selected = ref<Selection>('all')
const direction = ref<DirectionFilter>('all')
const hideLive = ref(true)
const onlyRejected = ref(false)
const shown = ref(PAGE)
const expanded = ref(new Set<number>())

const KIND_CLASS: Record<string, string> = {
  telemetry: 'bg-primary/10 text-primary-ink',
  live: 'bg-primary/10 text-primary-ink',
  log: 'bg-muted text-foreground',
  cmd: 'bg-warning/15 text-warning',
  ack: 'bg-warning/15 text-warning',
  components: 'bg-success/10 text-success',
  status: 'bg-muted text-muted-foreground',
  info: 'bg-muted text-muted-foreground',
  diag: 'bg-primary/10 text-primary-ink',
}
const TEST_ICON = { test_led_ring: Lightbulb, test_speaker: Volume2, test_gps: Satellite } as const
const STATE_DOT: Record<string, string> = {
  ok: 'bg-success',
  error: 'bg-destructive',
  missing: 'bg-muted-foreground',
  unchecked: 'bg-warning',
  disabled: 'bg-muted-foreground/40',
}
const STATE_LABEL: Record<string, string> = {
  ok: 'Werkt',
  error: 'Fout',
  missing: 'Niet gevonden',
  unchecked: 'Nog testen',
  disabled: 'Uitgezet',
}

function addHistory(data: unknown): void {
  if (typeof data !== 'object' || data === null) return
  const next = { ...history.value }
  for (const [key, value] of Object.entries(data)) {
    const number = typeof value === 'boolean' ? Number(value) : value
    if (typeof number !== 'number' || !Number.isFinite(number)) continue
    next[key] = [...(next[key] ?? []), number].slice(-MAX_HISTORY)
  }
  history.value = next
}

function dataOf(message: RawMessage): unknown {
  const parsed = message.parsed as { data?: unknown } | null
  return message.valid && (message.kind === 'telemetry' || message.kind === 'live') ? parsed?.data : undefined
}

function append(incoming: RawMessage[]): void {
  if (!incoming.length) return
  const all = messages.value
  all.push(...incoming)
  if (all.length > MAX_MESSAGES) all.splice(0, all.length - MAX_MESSAGES)
  for (const message of incoming) addHistory(dataOf(message))
  triggerRef(messages)
}

async function load(): Promise<void> {
  try {
    const [journal, telemetry] = await Promise.all([
      listMessages(props.deviceId, MAX_MESSAGES),
      listTelemetry(props.deviceId, MAX_HISTORY),
    ])
    for (const point of [...telemetry].reverse()) addHistory(point.data)
    // The journal also holds the telemetry from the database: only take its live messages into the history
    const oldestFirst = [...journal].reverse()
    messages.value = oldestFirst
    for (const message of oldestFirst) if (message.kind === 'live') addHistory(dataOf(message))
  } catch (error) {
    loadError.value = apiErrorMessage(error, 'De berichten konden niet worden geladen.')
  } finally {
    loading.value = false
  }
}

function handleEvent(event: DeviceEvent): void {
  if (event.type !== 'raw' || event.device_id !== props.deviceId) return
  const message: RawMessage = { ...event }
  if (messages.value.some((m) => m.seq === message.seq)) return
  if (paused.value) {
    waiting.value = [...waiting.value, message]
    return
  }
  append([message])
}

function togglePause(): void {
  paused.value = !paused.value
  if (!paused.value) {
    append(waiting.value)
    waiting.value = []
  }
}

const tags = computed(() => tagMessages(messages.value))

function countFor(id: Selection): number {
  if (id === 'all') return messages.value.length
  let n = 0
  for (const parts of tags.value.values()) if (parts.includes(id)) n++
  return n
}

const parts = computed(() =>
  COMPONENT_IDS.map((id) => ({
    id,
    label: PARTS[id].label,
    state: props.components?.[id]?.state ?? null,
    count: countFor(id),
  })),
)

/** Newest first, after the filters. */
const visible = computed(() => {
  const result: RawMessage[] = []
  const all = messages.value
  for (let i = all.length - 1; i >= 0; i--) {
    const m = all[i]!
    if (selected.value !== 'all' && !tags.value.get(m.seq)?.includes(selected.value)) continue
    if (direction.value !== 'all' && m.direction !== direction.value) continue
    if (hideLive.value && m.kind === 'live') continue
    if (onlyRejected.value && m.valid) continue
    result.push(m)
  }
  return result
})

/** Diag messages of the selected part (GPS, microphone), oldest first. */
const samples = computed(() =>
  selected.value !== 'all' && hasDiag(selected.value) ? diagSamples(messages.value, selected.value) : [],
)

const rejectedCount = computed(() => messages.value.filter((m) => !m.valid).length)

const part = computed(() => (selected.value === 'all' ? null : PARTS[selected.value]))
const partState = computed(() => (selected.value === 'all' ? null : (props.components?.[selected.value] ?? null)))
const partValues = computed(() =>
  (part.value?.values ?? []).map((v) => {
    const values = history.value[v.key] ?? []
    const last = values[values.length - 1]
    return { key: v.key, text: last === undefined ? '—' : v.format(last), values }
  }),
)

function toggle(seq: number): void {
  const next = new Set(expanded.value)
  if (next.has(seq)) next.delete(seq)
  else next.add(seq)
  expanded.value = next
}

function select(id: Selection): void {
  selected.value = id
  shown.value = PAGE
}

function formatTime(iso: string): string {
  const date = new Date(iso)
  return `${date.toLocaleTimeString('nl-NL')}.${String(date.getMilliseconds()).padStart(3, '0')}`
}

function pretty(message: RawMessage): string {
  return message.parsed === null ? message.raw : JSON.stringify(message.parsed, null, 2)
}

function exportText(): string {
  return JSON.stringify([...visible.value].reverse(), null, 2)
}

async function copy(): Promise<void> {
  try {
    await navigator.clipboard.writeText(exportText())
    toast.success(`${visible.value.length} berichten gekopieerd.`)
  } catch {
    toast.error('Kopiëren lukte niet. Gebruik Downloaden.')
  }
}

function download(): void {
  const blob = new Blob([exportText()], { type: 'application/json' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `${props.deviceId}-${selected.value}-berichten.json`
  link.click()
  URL.revokeObjectURL(url)
}

onMounted(load)
defineExpose({ handleEvent })
</script>

<template>
  <div class="grid gap-4 md:grid-cols-[13rem_minmax(0,1fr)]" data-testid="debug-panel">
    <nav class="flex flex-wrap gap-1 md:flex-col md:flex-nowrap" aria-label="Onderdelen">
      <button
        type="button"
        :class="[
          'flex items-center justify-between gap-2 rounded-lg px-3 py-1.5 text-left text-sm',
          selected === 'all' ? 'bg-primary text-primary-foreground' : 'hover:bg-muted',
        ]"
        data-testid="debug-part-all"
        @click="select('all')"
      >
        <span class="font-medium">Alle berichten</span>
        <span class="tabular-nums opacity-70">{{ messages.length }}</span>
      </button>
      <button
        v-for="p in parts"
        :key="p.id"
        type="button"
        :class="[
          'flex items-center justify-between gap-2 rounded-lg px-3 py-1.5 text-left text-sm',
          selected === p.id ? 'bg-primary text-primary-foreground' : 'hover:bg-muted',
        ]"
        :data-testid="`debug-part-${p.id}`"
        @click="select(p.id)"
      >
        <span class="flex items-center gap-2">
          <span
            :class="['size-2 shrink-0 rounded-full', p.state ? STATE_DOT[p.state] : 'bg-muted-foreground/40']"
            :title="p.state ? STATE_LABEL[p.state] : 'Onbekend'"
            aria-hidden="true"
          />
          {{ p.label }}
        </span>
        <span class="tabular-nums opacity-70" :data-testid="`debug-count-${p.id}`">{{ p.count }}</span>
      </button>
    </nav>

    <div class="flex min-w-0 flex-col gap-4">
      <section
        v-if="part && selected !== 'all'"
        class="bg-card flex flex-col gap-3 rounded-xl border p-4"
        data-testid="debug-part-header"
      >
        <div class="flex flex-wrap items-center justify-between gap-2">
          <h2 class="text-lg font-semibold">{{ part.label }}</h2>
          <span class="text-muted-foreground text-sm">
            {{ partState ? (STATE_LABEL[partState.state] ?? partState.state) : 'Nog niet gemeld' }}
          </span>
        </div>
        <p
          v-if="partState?.detail"
          class="bg-muted/50 rounded-lg p-2 font-mono text-xs break-words"
          data-testid="debug-part-detail"
        >
          {{ partState.detail }}
        </p>
        <ul v-if="partValues.length" class="flex flex-col gap-2">
          <li v-for="v in partValues" :key="v.key" class="flex flex-wrap items-center justify-between gap-3">
            <span class="font-mono text-xs">{{ v.key }}</span>
            <span class="flex items-center gap-3">
              <Sparkline :values="v.values" />
              <span class="w-28 text-right text-sm font-semibold tabular-nums" :data-testid="`debug-value-${v.key}`">
                {{ v.text }}
              </span>
            </span>
          </li>
        </ul>
        <Button
          v-if="part.test"
          variant="outline"
          size="sm"
          class="self-start"
          :disabled="busy || !online"
          :title="online ? undefined : 'De controller is niet verbonden'"
          :data-testid="`debug-test-${selected}`"
          @click="emit('test', part.test)"
        >
          <component :is="TEST_ICON[part.test]" aria-hidden="true" />
          {{ part.test }}
        </Button>
      </section>

      <DiagCard
        v-if="selected !== 'all' && hasDiag(selected)"
        :part="selected"
        :samples="samples"
        :online="online"
        :busy="busy"
        @command="(name, args) => emit('command', name, args)"
      />

      <section class="bg-card flex flex-col gap-3 rounded-xl border p-4">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <h2 class="text-lg font-semibold">Berichten</h2>
          <div class="flex flex-wrap gap-2">
            <Button variant="outline" size="sm" data-testid="debug-pause" @click="togglePause">
              <component :is="paused ? Play : Pause" aria-hidden="true" />
              {{ paused ? `Verder (${waiting.length})` : 'Pauzeren' }}
            </Button>
            <Button variant="outline" size="sm" :disabled="!visible.length" @click="copy">
              <Copy aria-hidden="true" />
              Kopiëren
            </Button>
            <Button variant="outline" size="sm" :disabled="!visible.length" @click="download">
              <Download aria-hidden="true" />
              Downloaden
            </Button>
          </div>
        </div>

        <div class="flex flex-wrap items-center gap-x-4 gap-y-2 text-sm">
          <label class="flex items-center gap-2">
            Richting
            <select v-model="direction" class="bg-background rounded-md border px-2 py-1" data-testid="debug-direction">
              <option value="all">Beide</option>
              <option value="in">Van de controller</option>
              <option value="out">Naar de controller</option>
            </select>
          </label>
          <label class="flex items-center gap-2">
            <input v-model="hideLive" type="checkbox" data-testid="debug-hide-live" />
            Live-berichten verbergen
          </label>
          <label class="flex items-center gap-2">
            <input v-model="onlyRejected" type="checkbox" data-testid="debug-only-rejected" />
            Alleen afgekeurd ({{ rejectedCount }})
          </label>
        </div>

        <p v-if="loading" class="text-muted-foreground text-sm">Berichten laden…</p>
        <p v-else-if="loadError" class="text-destructive text-sm">{{ loadError }}</p>
        <p v-else-if="!visible.length" class="text-muted-foreground text-sm" data-testid="debug-empty">
          Geen berichten. De backend bewaart ze vanaf zijn laatste start, alleen in het geheugen.
        </p>

        <ol v-else class="flex flex-col divide-y font-mono text-xs" data-testid="debug-messages">
          <li
            v-for="m in visible.slice(0, shown)"
            :key="m.seq"
            :class="['py-1', !m.valid && 'bg-destructive/5']"
            :data-testid="`debug-message-${m.seq}`"
            :data-valid="m.valid"
          >
            <button
              type="button"
              class="flex w-full min-w-0 items-start gap-2 text-left"
              :aria-expanded="expanded.has(m.seq)"
              @click="toggle(m.seq)"
            >
              <span class="text-muted-foreground shrink-0 tabular-nums">{{ formatTime(m.at) }}</span>
              <component
                :is="m.direction === 'in' ? ArrowDownLeft : ArrowUpRight"
                :class="['size-4 shrink-0', m.direction === 'in' ? 'text-primary-ink' : 'text-warning']"
                :aria-label="m.direction === 'in' ? 'van de controller' : 'naar de controller'"
              />
              <span
                :class="[
                  'shrink-0 rounded px-1.5 font-sans font-medium',
                  m.valid ? (KIND_CLASS[m.kind ?? ''] ?? 'bg-muted') : 'bg-destructive/15 text-destructive',
                ]"
              >
                {{ m.kind ?? '?' }}
              </span>
              <span :class="['min-w-0 break-words', !m.valid && 'text-destructive']">
                <template v-if="!m.valid">Afgekeurd: {{ m.error }} · </template>
                {{ summarize(m, selected === 'all' ? undefined : selected) }}
              </span>
            </button>
            <div v-if="expanded.has(m.seq)" class="mt-1 flex flex-col gap-1 pl-6" data-testid="debug-message-raw">
              <p class="text-muted-foreground">{{ m.topic }} · {{ m.size }} bytes</p>
              <pre class="bg-muted/50 overflow-x-auto rounded-lg p-2 whitespace-pre-wrap break-all">{{
                pretty(m)
              }}</pre>
            </div>
          </li>
        </ol>
        <Button v-if="visible.length > shown" variant="ghost" size="sm" class="self-start" @click="shown += PAGE">
          Meer tonen ({{ visible.length - shown }})
        </Button>
      </section>
    </div>
  </div>
</template>
