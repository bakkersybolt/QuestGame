<script setup lang="ts">
/**
 * Onderdelen: every part of the controller with its state (from the `components` message) and its latest
 * measurement (telemetry, or live while Live runs). The led ring and the speaker cannot check themselves: they get a
 * test button that sends `test_led_ring` / `test_speaker`. The GPS has a satellite test for outside (`test_gps`,
 * shown on the led ring); its result comes back as the detail of the part.
 */
import {
  CircleCheck,
  CircleHelp,
  CircleMinus,
  CircleX,
  Lightbulb,
  Satellite,
  TriangleAlert,
  Volume2,
} from '@lucide/vue'
import { computed } from 'vue'

import { Button } from '@/components/ui/button'
import { timeAgo } from '@/lib/time'
import { COMPONENT_IDS, type ComponentId, type Components, type Measurement } from '@/types/device'

type TestCommand = 'test_led_ring' | 'test_speaker' | 'test_gps'

const props = defineProps<{
  components: Components | null | undefined
  componentsAt?: string | null
  /** Latest values per measurement key (telemetry, merged with live). */
  data: Record<string, Measurement>
  online: boolean
  /** True while a command is being sent. */
  busy: boolean
}>()

const emit = defineEmits<{ test: [command: TestCommand] }>()

interface Value {
  key: string
  format: (value: Measurement) => string
}

const number = (digits: number, unit: string) => (value: Measurement) =>
  typeof value === 'number'
    ? `${value.toLocaleString('nl-NL', { maximumFractionDigits: digits, minimumFractionDigits: digits })} ${unit}`.trim()
    : String(value)

const PARTS: Record<ComponentId, { label: string; values: Value[]; test?: TestCommand }> = {
  imu: {
    label: 'Beweging',
    values: [
      { key: 'steps', format: number(0, 'stappen') },
      { key: 'accel_g', format: number(2, 'g') },
    ],
  },
  compass: { label: 'Kompas', values: [{ key: 'heading_deg', format: number(0, '°') }] },
  climate: {
    label: 'Temperatuur en vocht',
    values: [
      { key: 'temp_c', format: number(1, '°C') },
      { key: 'humidity', format: number(0, '%') },
    ],
  },
  gps: { label: 'GPS', values: [{ key: 'gps_sats', format: number(0, 'satellieten') }], test: 'test_gps' },
  battery: {
    label: 'Batterij',
    values: [
      { key: 'battery_pct', format: number(0, '%') },
      { key: 'battery_v', format: number(2, 'V') },
    ],
  },
  camera: { label: 'Camera', values: [] },
  storage: { label: 'microSD', values: [] },
  microphone: { label: 'Microfoon', values: [{ key: 'mic_db', format: number(0, 'dB') }] },
  speaker: { label: 'Speaker', values: [], test: 'test_speaker' },
  led_ring: { label: 'Led-ring', values: [], test: 'test_led_ring' },
  keypad: {
    label: 'Keypad',
    values: [
      { key: 'keypad_key', format: (v) => (v === 0 ? 'geen toets' : `toets ${String(v)}`) },
      { key: 'keypad_mv', format: number(0, 'mV') },
    ],
  },
  // Telemetry sends a boolean, the live stream 0/1
  button: { label: 'Duimknop', values: [{ key: 'button_pressed', format: (v) => (v ? 'ingedrukt' : 'los') }] },
}

const TEST_LABEL: Record<TestCommand, string> = {
  test_led_ring: 'Laten draaien',
  test_speaker: 'Toon afspelen',
  test_gps: 'Satelliettest',
}
const TEST_ICON = { test_led_ring: Lightbulb, test_speaker: Volume2, test_gps: Satellite } as const
const TEST_TITLE: Partial<Record<TestCommand, string>> = {
  test_gps: 'Ga 15 minuten naar buiten: led 1 rood, een groene led per satelliet. De duimknop stopt de test.',
}

const STATES = {
  ok: { label: 'Werkt', icon: CircleCheck, class: 'bg-success/10 text-success' },
  missing: { label: 'Niet gevonden', icon: CircleX, class: 'bg-muted text-muted-foreground' },
  error: { label: 'Fout', icon: TriangleAlert, class: 'bg-destructive/10 text-destructive' },
  unchecked: { label: 'Nog testen', icon: CircleHelp, class: 'bg-muted text-warning' },
  disabled: { label: 'Uitgezet', icon: CircleMinus, class: 'bg-muted text-muted-foreground' },
  unknown: { label: 'Onbekend', icon: CircleHelp, class: 'bg-muted text-muted-foreground' },
} as const
type StateKey = keyof typeof STATES

function stateOf(id: ComponentId): StateKey {
  const state = props.components?.[id]?.state
  if (state === undefined) return 'unknown'
  return state in STATES ? (state as StateKey) : 'unknown'
}

const rows = computed(() =>
  COMPONENT_IDS.map((id) => {
    const part = PARTS[id]
    return {
      id,
      label: part.label,
      test: part.test,
      state: STATES[stateOf(id)],
      disabled: stateOf(id) === 'disabled',
      detail: props.components?.[id]?.detail ?? null,
      values: part.values.flatMap((v) => (v.key in props.data ? [v.format(props.data[v.key]!)] : [])),
    }
  }),
)

const working = computed(() => COMPONENT_IDS.filter((id) => stateOf(id) === 'ok').length)
/** Parts turned off in the firmware do not count. */
const counted = computed(() => COMPONENT_IDS.filter((id) => stateOf(id) !== 'disabled').length)
</script>

<template>
  <section class="bg-card flex flex-col gap-3 rounded-xl border p-4" data-testid="components">
    <div class="flex flex-wrap items-baseline justify-between gap-2">
      <h2 class="text-lg font-semibold">Onderdelen</h2>
      <p v-if="components" class="text-muted-foreground text-sm" data-testid="components-summary">
        {{ working }} van {{ counted }} werken · gemeld {{ timeAgo(componentsAt ?? null) }}
      </p>
    </div>

    <p v-if="!components" class="text-muted-foreground text-sm" data-testid="components-empty">
      Deze controller meldt zijn onderdelen nog niet. Zet firmware 0.3.0 of nieuwer op de controller.
    </p>

    <template v-else>
      <p v-if="!online" class="text-muted-foreground text-sm">
        De controller is offline: dit is de laatst gemelde stand.
      </p>
      <ul class="grid gap-2 sm:grid-cols-2">
        <li
          v-for="row in rows"
          :key="row.id"
          class="bg-muted/50 flex flex-col gap-1.5 rounded-lg p-3"
          :data-testid="`component-${row.id}`"
        >
          <div class="flex items-center justify-between gap-2">
            <span class="font-semibold">{{ row.label }}</span>
            <span
              :class="['inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-medium', row.state.class]"
              :data-testid="`component-state-${row.id}`"
            >
              <component :is="row.state.icon" class="size-3.5" aria-hidden="true" />
              {{ row.state.label }}
            </span>
          </div>
          <p v-if="row.values.length && !row.disabled" class="text-sm" :data-testid="`component-values-${row.id}`">
            {{ row.values.join(' · ') }}
          </p>
          <p v-if="row.detail" class="text-muted-foreground text-xs">{{ row.detail }}</p>
          <Button
            v-if="row.test"
            variant="outline"
            size="sm"
            class="self-start"
            :disabled="busy || !online"
            :title="online ? TEST_TITLE[row.test] : 'De controller is niet verbonden'"
            :data-testid="`component-test-${row.id}`"
            @click="emit('test', row.test)"
          >
            <component :is="TEST_ICON[row.test]" aria-hidden="true" />
            {{ TEST_LABEL[row.test] }}
          </Button>
        </li>
      </ul>
    </template>
  </section>
</template>
