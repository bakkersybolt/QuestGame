<script setup lang="ts">
/**
 * The broker account of a device, shown once (after creating it or a new password). The backend does not keep
 * the password: whoever closes this without setting up the device needs a new password later.
 */
import { KeyRound } from '@lucide/vue'

import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import type { DeviceCredentials } from '@/types/device'

defineProps<{ credentials: DeviceCredentials }>()
defineEmits<{ close: [] }>()
</script>

<template>
  <Alert data-testid="credentials">
    <KeyRound aria-hidden="true" />
    <AlertTitle>Stel het apparaat nu in</AlertTitle>
    <AlertDescription class="flex flex-col gap-3">
      <p>
        Sluit de ESP32 met de firmware van deze app aan via USB en voer in de projectmap uit (dit geeft het apparaat een
        eigen wachtwoord):
      </p>
      <code class="bg-muted block rounded px-2 py-1.5 font-mono text-xs break-all">
        backend/.venv/bin/python tools/provision_device.py --device-id {{ credentials.device_id }}
      </code>
      <p>Of stel het zelf in (bijvoorbeeld via BLE) met deze gegevens. Het wachtwoord zie je maar één keer.</p>
      <dl class="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 font-mono text-xs">
        <dt class="text-muted-foreground">Gebruiker</dt>
        <dd class="break-all">{{ credentials.mqtt_username }}</dd>
        <dt class="text-muted-foreground">Wachtwoord</dt>
        <dd class="break-all" data-testid="credentials-password">{{ credentials.mqtt_password }}</dd>
        <template v-if="credentials.mqtt_uri">
          <dt class="text-muted-foreground">Broker</dt>
          <dd class="break-all">{{ credentials.mqtt_uri }}</dd>
        </template>
      </dl>
      <Button variant="outline" size="sm" class="self-start" @click="$emit('close')">Klaar</Button>
    </AlertDescription>
  </Alert>
</template>
