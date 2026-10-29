<script setup lang="ts">
/** What the controller is now: firmware, board, IP and why it last started, with a warning after a rollback. */
import { TriangleAlert } from '@lucide/vue'
import { computed } from 'vue'

import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import type { Device, ResetReason } from '@/types/device'

const props = defineProps<{ device: Device }>()

const RESET_REASONS: Record<ResetReason, string> = {
  power_on: 'Normaal aangezet',
  software: 'Herstart door software',
  panic: 'Vastgelopen',
  watchdog: 'Watchdog',
  brownout: 'Te lage spanning',
  deep_sleep: 'Wakker uit diepe slaap',
  ota_rollback: 'Teruggezet na mislukte update',
  unknown: 'Onbekend',
}

/** The backend passes the reason on as is; anything outside the contract list reads as "Onbekend". */
const resetReason = computed(() => {
  const reason = props.device.reset_reason
  if (reason === null) return null
  return Object.keys(RESET_REASONS).includes(reason) ? RESET_REASONS[reason] : RESET_REASONS.unknown
})

const rows = computed(() => [
  { key: 'firmware', label: 'Firmware', value: props.device.firmware },
  { key: 'board', label: 'Bord', value: props.device.board },
  { key: 'ip', label: 'IP-adres', value: props.device.ip },
  { key: 'reset-reason', label: 'Opstartreden', value: resetReason.value },
])
</script>

<template>
  <section class="bg-card flex flex-col gap-3 rounded-xl border p-4" data-testid="device-info">
    <h2 class="text-lg font-semibold">Controller</h2>
    <Alert v-if="device.reset_reason === 'ota_rollback'" variant="destructive" data-testid="rollback-warning">
      <TriangleAlert aria-hidden="true" />
      <AlertTitle>Update teruggedraaid</AlertTitle>
      <AlertDescription>De laatste update startte niet goed op; de vorige versie draait weer</AlertDescription>
    </Alert>
    <dl class="grid grid-cols-2 gap-2">
      <div v-for="row in rows" :key="row.key" class="bg-muted/50 rounded-lg p-2">
        <dt class="text-muted-foreground text-xs">{{ row.label }}</dt>
        <dd class="font-semibold break-words" :data-testid="`info-${row.key}`">{{ row.value ?? 'Nog niet bekend' }}</dd>
      </div>
    </dl>
  </section>
</template>
