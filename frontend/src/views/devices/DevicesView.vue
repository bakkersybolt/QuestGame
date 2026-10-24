<script setup lang="ts">
/** Apparaten: all devices with their live status, and a new device with its own broker account. */
import { toTypedSchema } from '@vee-validate/zod'
import { Cpu, Info, Plus } from '@lucide/vue'
import { useForm } from 'vee-validate'
import { onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { toast } from 'vue-sonner'
import { z } from 'zod'

import FormAlert from '@/components/common/FormAlert.vue'
import CredentialsPanel from '@/components/devices/CredentialsPanel.vue'
import DeviceStatusBadge from '@/components/devices/DeviceStatusBadge.vue'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { FormControl, FormField, FormItem, FormLabel, FormMessage } from '@/components/ui/form'
import { Input } from '@/components/ui/input'
import { useDeviceStream } from '@/composables/useDeviceStream'
import { useFormFeedback } from '@/composables/useFormFeedback'
import { apiErrorMessage } from '@/composables/useApiError'
import { timeAgo } from '@/lib/time'
import { createDevice, listDevices } from '@/services/devices'
import type { Device, DeviceCredentials, DeviceEvent } from '@/types/device'

const devices = ref<Device[]>([])
const loading = ref(true)
const loadError = ref<string | null>(null)
const credentials = ref<DeviceCredentials | null>(null)

async function load(): Promise<void> {
  try {
    devices.value = await listDevices()
    loadError.value = null
  } catch (error) {
    loadError.value = apiErrorMessage(error, 'De apparaten konden niet worden geladen.')
  } finally {
    loading.value = false
  }
}

function onEvent(event: DeviceEvent): void {
  if (event.type === 'hello') return
  const device = devices.value.find((d) => d.device_id === event.device_id)
  if (!device) {
    void load() // a device created elsewhere (the simulator, another tab)
    return
  }
  if (event.type === 'status') device.online = event.state === 'online'
  if (event.type === 'telemetry') device.online = true
  if (event.type === 'status' || event.type === 'telemetry') device.last_seen_at = event.at
  if (event.type === 'info') device.firmware = event.firmware
}

const { connected, brokerConnected } = useDeviceStream(onEvent)

const form = useForm({
  validationSchema: toTypedSchema(z.object({ name: z.string().trim().min(1, 'Geef het apparaat een naam.').max(100) })),
  initialValues: { name: '' },
})
const { formError, submit } = useFormFeedback(form, {
  fallback: 'Het apparaat kon niet worden aangemaakt.',
  messages: { 503: 'De MQTT-broker is niet bereikbaar. Start hem met appcreator dev en probeer het opnieuw.' },
})
const saving = ref(false)

const onSubmit = submit(async (values) => {
  saving.value = true
  try {
    const created = await createDevice(values.name)
    devices.value = [...devices.value, created].sort((a, b) => a.name.localeCompare(b.name))
    credentials.value = created.credentials
    form.resetForm()
    toast.success(`Apparaat ‘${created.name}’ aangemaakt.`)
  } finally {
    saving.value = false
  }
})

onMounted(load)
</script>

<template>
  <div class="mx-auto flex max-w-4xl flex-col gap-6 py-2">
    <header class="flex flex-wrap items-end justify-between gap-2">
      <div class="flex flex-col gap-1">
        <h1 class="text-2xl font-bold">Apparaten</h1>
        <p class="text-muted-foreground">De ESP32's van deze app, met hun status van dit moment.</p>
      </div>
      <span data-testid="live" class="text-muted-foreground text-xs">
        {{ connected ? 'Live bijgewerkt' : 'Live verbinding maken…' }}
      </span>
    </header>

    <Alert v-if="!brokerConnected" data-testid="broker-down">
      <Info aria-hidden="true" />
      <AlertTitle>Geen verbinding met de MQTT-broker</AlertTitle>
      <AlertDescription>Apparaten kunnen nu niets sturen of ontvangen. Draait `appcreator dev`?</AlertDescription>
    </Alert>

    <CredentialsPanel v-if="credentials" :credentials="credentials" @close="credentials = null" />

    <section class="bg-card flex flex-col gap-3 rounded-xl border p-4">
      <p v-if="loading" class="text-muted-foreground">Apparaten laden…</p>
      <FormAlert v-else-if="loadError" data-testid="load-error">{{ loadError }}</FormAlert>
      <div v-else-if="devices.length === 0" data-testid="no-devices" class="flex flex-col gap-1 py-4 text-center">
        <Cpu class="text-muted-foreground mx-auto size-8" aria-hidden="true" />
        <p class="font-medium">Nog geen apparaten</p>
        <p class="text-muted-foreground text-sm">
          Voeg er hieronder een toe, of probeer het zonder hardware met
          <code class="font-mono text-xs">backend/.venv/bin/python tools/simulate_device.py</code>.
        </p>
      </div>
      <ul v-else class="flex flex-col">
        <li v-for="device in devices" :key="device.device_id">
          <RouterLink
            :to="{ name: 'device', params: { deviceId: device.device_id } }"
            :data-testid="`device-${device.device_id}`"
            class="hover:bg-muted flex flex-wrap items-center gap-3 rounded-lg px-2 py-2"
          >
            <div class="min-w-0 flex-1">
              <p class="truncate font-medium">{{ device.name }}</p>
              <p class="text-muted-foreground text-sm">
                {{ device.device_id }} · laatst gezien {{ timeAgo(device.last_seen_at) }}
                <template v-if="device.firmware"> · firmware {{ device.firmware }}</template>
              </p>
            </div>
            <DeviceStatusBadge :online="device.online" />
          </RouterLink>
        </li>
      </ul>
    </section>

    <section class="bg-card flex flex-col gap-4 rounded-xl border p-4">
      <h2 class="text-lg font-semibold">Apparaat toevoegen</h2>
      <form class="flex flex-col gap-4" novalidate @submit.prevent="onSubmit">
        <FormField v-slot="{ componentField }" name="name">
          <FormItem>
            <FormLabel>Naam</FormLabel>
            <FormControl>
              <Input v-bind="componentField" placeholder="Bijvoorbeeld: Kas links" :disabled="saving" />
            </FormControl>
            <FormMessage />
          </FormItem>
        </FormField>
        <FormAlert v-if="formError">{{ formError }}</FormAlert>
        <Button type="submit" class="self-start" :disabled="saving">
          <Plus aria-hidden="true" />
          {{ saving ? 'Aanmaken…' : 'Aanmaken' }}
        </Button>
      </form>
    </section>
  </div>
</template>
