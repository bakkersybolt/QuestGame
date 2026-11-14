<script setup lang="ts">
/**
 * #12 Metingen, the tiles "Nu" (sprint 6b, track D): communicator, communication energy, open quest, battery and
 * sensors. A click jumps to the lane of the timeline (`select`), the communicator and sensors to #9.
 */
import { computed } from 'vue'
import { RouterLink } from 'vue-router'

import { questTypeLabel } from '@/components/outings/outingDisplay'
import { cn } from '@/lib/utils'
import type { MetricsNow } from '@/types'

const props = defineProps<{ now: MetricsNow }>()
const emit = defineEmits<{ select: [lane: string] }>()

const TIME = new Intl.DateTimeFormat('nl-NL', { timeZone: 'Europe/Amsterdam', hour: '2-digit', minute: '2-digit' })
const DATE_TIME = new Intl.DateTimeFormat('nl-NL', {
  timeZone: 'Europe/Amsterdam',
  day: 'numeric',
  month: 'short',
  hour: '2-digit',
  minute: '2-digit',
})

function when(iso: string): string {
  const at = new Date(iso)
  const today = new Date().toDateString() === at.toDateString()
  return (today ? TIME : DATE_TIME).format(at)
}

const device = computed(() => props.now.device)
const deviceDetail = computed(() => {
  const d = device.value
  if (!d) return 'Nog geen communicator gekoppeld'
  const parts = [d.last_seen_at ? `Laatste contact ${when(d.last_seen_at)}` : 'Nog geen contact']
  if (d.firmware) parts.push(`firmware ${d.firmware}`)
  return parts.join(' · ')
})

const energyDetail = computed(() => {
  const change = props.now.energy?.last_change
  if (!change) return 'Nog geen wijziging'
  const before = change.energy_before
  const after = change.energy_after
  const diff = before !== null && before !== undefined && after !== null && after !== undefined ? after - before : null
  const amount = diff === null ? 'Start' : `${diff >= 0 ? '+' : ''}${diff}`
  return `${amount} om ${when(change.occurred_at)}`
})

const questDetail = computed(() => {
  const quest = props.now.quest
  if (!quest) return 'Geen open opdracht'
  const parts = [`+${quest.reward}%`]
  if (quest.series_step !== null && quest.series_total !== null)
    parts.unshift(`Verder opladen, ${quest.series_step} van ${quest.series_total}`)
  return parts.join(' · ')
})

const batteryDetail = computed(() => {
  const battery = props.now.battery
  if (!battery) return 'Nog niet gemeten'
  if (battery.hours_left === null) return `Gemeten ${when(battery.measured_at)}`
  return `≈ ${battery.hours_left.toLocaleString('nl-NL', { maximumFractionDigits: 1 })} uur loggen over`
})

const sensorsTitle = computed(() => {
  const count = props.now.sensors.not_ok
  if (count === 0) return 'Alles in orde'
  return count === 1 ? '1 aandachtspunt' : `${count} aandachtspunten`
})

const tileClass =
  'bg-card text-card-foreground flex min-w-0 flex-col gap-0.5 rounded-lg border-2 p-3 text-left transition hover:border-accent focus-visible:outline-2 focus-visible:outline-ring'
const keyClass = 'text-muted-foreground text-xs font-bold tracking-wide uppercase'
const valueClass = 'truncate text-xl font-extrabold tabular-nums'
const detailClass = 'text-muted-foreground text-xs'
</script>

<template>
  <div class="grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-5" aria-label="Nu" data-testid="now-tiles">
    <component
      :is="device ? RouterLink : 'div'"
      :to="device ? { name: 'device', params: { deviceId: device.device_id } } : undefined"
      :class="tileClass"
      data-testid="now-device"
    >
      <span :class="keyClass">Communicator</span>
      <span
        :class="cn(valueClass, device?.online ? 'text-success' : 'text-muted-foreground')"
        data-testid="now-device-state"
      >
        {{ device ? (device.online ? 'Online' : 'Offline') : '–' }}
      </span>
      <span :class="detailClass">{{ deviceDetail }}</span>
    </component>

    <button type="button" :class="tileClass" data-testid="now-energy" @click="emit('select', 'energy')">
      <span :class="keyClass">Communicatie-energie</span>
      <span :class="valueClass" data-testid="now-energy-value">{{ now.energy ? `${now.energy.value}%` : '–' }}</span>
      <span :class="detailClass" data-testid="now-energy-detail">{{ energyDetail }}</span>
    </button>

    <button type="button" :class="tileClass" data-testid="now-quest" @click="emit('select', 'quest')">
      <span :class="keyClass">Open opdracht</span>
      <span class="truncate text-base font-extrabold" data-testid="now-quest-value">
        {{ now.quest ? questTypeLabel(now.quest.quest_type) : '–' }}
      </span>
      <span :class="detailClass" data-testid="now-quest-detail">{{ questDetail }}</span>
    </button>

    <button type="button" :class="tileClass" data-testid="now-battery" @click="emit('select', 'battery_pct')">
      <span :class="keyClass">Batterij</span>
      <span :class="valueClass" data-testid="now-battery-value">{{ now.battery ? `${now.battery.pct}%` : '–' }}</span>
      <span :class="detailClass" data-testid="now-battery-detail">{{ batteryDetail }}</span>
    </button>

    <component
      :is="device ? RouterLink : 'div'"
      :to="device ? { name: 'device', params: { deviceId: device.device_id } } : undefined"
      :class="tileClass"
      data-testid="now-sensors"
    >
      <span :class="keyClass">Sensoren</span>
      <span
        :class="cn('truncate text-base font-extrabold', now.sensors.not_ok > 0 ? 'text-warning' : 'text-success')"
        data-testid="now-sensors-value"
      >
        {{ sensorsTitle }}
      </span>
      <span :class="detailClass" data-testid="now-sensors-detail">{{ now.sensors.first ?? 'Alle onderdelen ok' }}</span>
    </component>
  </div>
</template>
