<script setup lang="ts">
/**
 * Diagnosis of one part on the Debug tab: start or stop `diag` and show the last diag message with the course of
 * every number. The GPS also gets the satellites in view and its NMEA sentences (without position: the firmware
 * removes it before sending).
 */
import { Activity, Square } from '@lucide/vue'
import { computed, onBeforeUnmount, ref } from 'vue'

import Sparkline from '@/components/devices/Sparkline.vue'
import { Button } from '@/components/ui/button'
import {
  DIAG_LABELS,
  DIAG_SECONDS,
  type DiagPart,
  type DiagSample,
  diagHistory,
  formatDiagValue,
  satellitesFromNmea,
} from '@/lib/diag'

const props = defineProps<{
  part: DiagPart
  samples: DiagSample[]
  online: boolean
  busy: boolean
}>()

const emit = defineEmits<{ command: [name: string, args: Record<string, unknown>] }>()

/** A diagnosis counts as running while messages keep coming (one per second). */
const RUNNING_WITHIN_MS = 3000

const now = ref(Date.now())
const timer = window.setInterval(() => (now.value = Date.now()), 1000)
onBeforeUnmount(() => window.clearInterval(timer))

const latest = computed(() => props.samples[props.samples.length - 1] ?? null)
const running = computed(
  () => latest.value !== null && now.value - new Date(latest.value.at).getTime() < RUNNING_WITHIN_MS,
)
const history = computed(() => diagHistory(props.samples))

const rows = computed(() =>
  Object.entries(latest.value?.data ?? {})
    .filter(([, value]) => !Array.isArray(value))
    .map(([key, value]) => ({
      key,
      label: DIAG_LABELS[key] ?? key,
      text: formatDiagValue(value),
      values: typeof value === 'number' ? (history.value[key] ?? []) : [],
    })),
)

const nmea = computed(() => {
  const lines = latest.value?.data.nmea
  return Array.isArray(lines) ? lines : []
})
const satellites = computed(() => satellitesFromNmea(nmea.value))

function start(): void {
  emit('command', 'diag', { component: props.part, seconds: DIAG_SECONDS })
}

function stop(): void {
  emit('command', 'diag', { component: props.part, seconds: 0 })
}

function snrWidth(snr: number | null): string {
  return `${Math.min(100, Math.max(0, ((snr ?? 0) / 50) * 100))}%`
}
</script>

<template>
  <section class="bg-card flex flex-col gap-3 rounded-xl border p-4" :data-testid="`diag-${part}`">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <h3 class="font-semibold">Diagnose</h3>
      <div class="flex flex-wrap items-center gap-2">
        <span
          class="text-muted-foreground text-sm"
          :data-testid="`diag-state-${part}`"
          :data-running="running ? 'true' : 'false'"
        >
          {{ running ? 'Loopt' : latest ? 'Gestopt' : 'Nog niet gestart' }}
        </span>
        <Button
          v-if="!running"
          size="sm"
          :disabled="busy || !online"
          :title="
            online
              ? `Stuurt ${DIAG_SECONDS / 60} minuten lang elke seconde de diagnose`
              : 'De controller is niet verbonden'
          "
          :data-testid="`diag-start-${part}`"
          @click="start"
        >
          <Activity aria-hidden="true" />
          Diagnose aan ({{ DIAG_SECONDS / 60 }} min)
        </Button>
        <Button
          v-else
          size="sm"
          variant="outline"
          :disabled="busy || !online"
          :data-testid="`diag-stop-${part}`"
          @click="stop"
        >
          <Square aria-hidden="true" />
          Stoppen
        </Button>
      </div>
    </div>

    <p v-if="!latest" class="text-muted-foreground text-sm">
      Zet de diagnose aan: de controller stuurt dan elke seconde wat hij van dit onderdeel weet. Daarvoor is firmware
      0.4.0 of nieuwer nodig.
    </p>

    <template v-else>
      <dl class="flex flex-col divide-y text-sm">
        <div
          v-for="row in rows"
          :key="row.key"
          class="flex flex-wrap items-center justify-between gap-x-3 gap-y-1 py-1"
          :data-testid="`diag-row-${row.key}`"
        >
          <dt class="flex min-w-0 flex-col">
            <span>{{ row.label }}</span>
            <span v-if="row.label !== row.key" class="text-muted-foreground font-mono text-xs">{{ row.key }}</span>
          </dt>
          <dd class="flex items-center gap-3">
            <Sparkline v-if="row.values.length > 1" :values="row.values" :width="96" :height="22" />
            <span class="text-right font-mono tabular-nums break-all" :data-testid="`diag-value-${row.key}`">
              {{ row.text }}
            </span>
          </dd>
        </div>
      </dl>

      <template v-if="part === 'gps'">
        <div class="flex flex-col gap-2" data-testid="diag-satellites">
          <h4 class="text-sm font-semibold">Satellieten in zicht ({{ satellites.length }})</h4>
          <p v-if="!satellites.length" class="text-muted-foreground text-sm">
            Geen satellieten in de laatste NMEA-zinnen. Binnen is dat normaal: ga naar buiten, met vrij zicht op de
            lucht.
          </p>
          <table v-else class="w-full text-left text-xs">
            <thead class="text-muted-foreground">
              <tr>
                <th class="py-1 font-medium">Systeem</th>
                <th class="py-1 font-medium">Id</th>
                <th class="py-1 font-medium">Hoogte</th>
                <th class="w-1/2 py-1 font-medium">Signaal (dB-Hz)</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="sat in satellites" :key="`${sat.system}-${sat.id}`" class="border-t">
                <td class="py-1">{{ sat.system }}</td>
                <td class="py-1 font-mono">{{ sat.id }}</td>
                <td class="py-1 font-mono">{{ sat.elevation ?? '—' }}°</td>
                <td class="py-1">
                  <span class="flex items-center gap-2">
                    <span class="bg-muted h-2 flex-1 overflow-hidden rounded-full">
                      <span class="bg-success block h-full rounded-full" :style="{ width: snrWidth(sat.snr) }" />
                    </span>
                    <span class="w-8 text-right font-mono">{{ sat.snr ?? '—' }}</span>
                  </span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <div class="flex flex-col gap-1">
          <h4 class="text-sm font-semibold">NMEA-zinnen (zonder positie)</h4>
          <p v-if="!nmea.length" class="text-muted-foreground text-sm">
            Geen zinnen ontvangen. Staat <span class="font-mono">nmea_bytes</span> op 0, dan levert de module nog niets
            aan.
          </p>
          <pre
            v-else
            class="bg-muted/50 overflow-x-auto rounded-lg p-2 font-mono text-xs whitespace-pre-wrap break-all"
            data-testid="diag-nmea"
            >{{ nmea.join('\n') }}</pre>
        </div>
      </template>
    </template>
  </section>
</template>
