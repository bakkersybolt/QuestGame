<script setup lang="ts">
/**
 * #9 Apparaten, tab Overzicht, block Koppeling: the 4-digit code a child types to connect this communicator
 * (`PUT /devices/{id}/login-code`, `null` clears it), the player link `/c/<deviceId>` (the QR code under the screw
 * cap), the linked player, the colour of the head (`mode`) and "Ontkoppelen" (`POST /devices/{id}/unlink`) after a
 * confirmation. Emits `updated` with the new code, player and mode; the screen merges them into its device.
 */
import { toTypedSchema } from '@vee-validate/zod'
import { useClipboard } from '@vueuse/core'
import { Copy, ExternalLink, Link2Off, Save, X } from '@lucide/vue'
import { useForm } from 'vee-validate'
import { computed, onMounted, ref, watch } from 'vue'
import { toast } from 'vue-sonner'
import { z } from 'zod'

import FormAlert from '@/components/common/FormAlert.vue'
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
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { FormControl, FormField, FormItem, FormLabel, FormMessage } from '@/components/ui/form'
import { Input } from '@/components/ui/input'
import { useApiError, type ApiErrorMessages } from '@/composables/useApiError'
import { useFormFeedback } from '@/composables/useFormFeedback'
import { cn } from '@/lib/utils'
import { api } from '@/services/api'
import { usePlayerStore } from '@/stores/player'
import type { Device, DeviceMode, LoginCodeUpdate } from '@/types'

export type DeviceLink = Pick<Device, 'login_code' | 'player_id' | 'mode'>

const props = defineProps<{ device: Device }>()
const emit = defineEmits<{ updated: [link: DeviceLink] }>()

const CODE_PATTERN = /^\d{4}$/
const CODE_FORMAT = 'Precies 4 cijfers'
const DEVICE_GONE = 'Dit apparaat bestaat niet (meer). Vernieuw de pagina.'
const ADMIN_ONLY = 'Dit mag alleen de beheerder'
/** Error code table (sprint 5): the screen passes the Dutch text itself, never the backend `detail`. */
const CODE_MESSAGES: ApiErrorMessages = {
  403: ADMIN_ONLY,
  404: DEVICE_GONE,
  409: 'Deze code is al in gebruik',
  422: CODE_FORMAT,
}
const UNLINK_MESSAGES: ApiErrorMessages = { 403: ADMIN_ONLY, 404: DEVICE_GONE }

/** The head of the communicator per mode (head.cpp, track E), with a dot in a matching theme colour. */
const MODE_LABELS: Record<DeviceMode, { text: string; dot: string }> = {
  unlinked: { text: 'Rood: niet verbonden', dot: 'bg-destructive' },
  low_energy: { text: 'Grijs: energie laag', dot: 'bg-muted-foreground' },
  connected: { text: 'Wit: verbonden', dot: 'bg-foreground' },
}

const playerStore = usePlayerStore()
const { showError } = useApiError()
const confirmUnlink = ref(false)
const busy = ref<'clear' | 'unlink' | null>(null)

const mode = computed(() => MODE_LABELS[props.device.mode ?? 'unlinked'])
const linked = computed(() => props.device.player_id != null)
const playerName = computed(() => {
  const player = playerStore.player
  if (!linked.value) return null
  return player && player.id === props.device.player_id ? player.name : `Speler ${props.device.player_id}`
})

const playerPath = computed(() => `/c/${encodeURIComponent(props.device.device_id)}`)
const playerUrl = computed(() => `${window.location.origin}${playerPath.value}`)
const { copy, isSupported: canCopy } = useClipboard({ legacy: true })

async function copyLink(): Promise<void> {
  try {
    await copy(playerUrl.value)
    toast.success('Spelerlink gekopieerd.')
  } catch {
    toast.error('Kopiëren lukte niet. Selecteer de link en kopieer hem zelf.')
  }
}

const form = useForm({
  validationSchema: toTypedSchema(z.object({ login_code: z.string().trim().regex(CODE_PATTERN, CODE_FORMAT) })),
  initialValues: { login_code: props.device.login_code ?? '' },
})
const { formError, submit, showApiError, clearError } = useFormFeedback(form, {
  fallback: 'De code kon niet worden opgeslagen.',
  messages: CODE_MESSAGES,
})

watch(
  () => props.device.login_code,
  (code) => form.resetForm({ values: { login_code: code ?? '' } }),
)

async function putCode(code: string | null): Promise<void> {
  const body: LoginCodeUpdate = { login_code: code }
  const device = (await api.put<Device>(`/devices/${props.device.device_id}/login-code`, body)).data
  emit('updated', { login_code: device.login_code ?? null, player_id: device.player_id ?? null, mode: device.mode })
}

const onSubmit = submit(async (values) => {
  await putCode(values.login_code)
  toast.success('Code opgeslagen.')
})

async function clearCode(): Promise<void> {
  busy.value = 'clear'
  clearError()
  try {
    await putCode(null)
    toast.success('Code gewist.')
  } catch (error) {
    await showApiError(error, { fallback: 'De code kon niet worden gewist.' })
  } finally {
    busy.value = null
  }
}

async function unlink(): Promise<void> {
  confirmUnlink.value = false
  busy.value = 'unlink'
  try {
    await api.post(`/devices/${props.device.device_id}/unlink`)
    emit('updated', { login_code: props.device.login_code ?? null, player_id: null, mode: 'unlinked' })
    toast.success('Ontkoppeld. De communicator zegt weer "Niet verbonden. Log in.".')
  } catch (error) {
    showError(error, 'Ontkoppelen lukte niet.', UNLINK_MESSAGES)
  } finally {
    busy.value = null
  }
}

/** The name of the linked player; without it the block shows "Speler <id>". */
async function loadPlayer(): Promise<void> {
  if (!linked.value || playerStore.player) return
  try {
    await playerStore.load()
  } catch {
    // Not essential for this block: it falls back to "Speler <id>".
  }
}

onMounted(loadPlayer)
watch(linked, loadPlayer)

const disabled = computed(() => busy.value !== null || form.isSubmitting.value)
</script>

<template>
  <Card data-testid="device-link">
    <CardHeader>
      <CardTitle>Koppeling</CardTitle>
      <CardDescription>Met de code van 4 cijfers verbindt een kind deze communicator met het spel.</CardDescription>
    </CardHeader>
    <CardContent class="flex flex-col gap-5">
      <dl class="grid gap-3 sm:grid-cols-3">
        <div class="bg-muted/50 flex flex-col gap-1 rounded-lg p-3">
          <dt class="text-muted-foreground text-sm">Code</dt>
          <dd v-if="device.login_code" class="font-mono text-2xl font-semibold tracking-widest" data-testid="link-code">
            {{ device.login_code }}
          </dd>
          <dd v-else class="text-warning text-sm font-semibold" data-testid="link-no-code">
            Kies een code; zet hem onder de schroefdop
          </dd>
        </div>
        <div class="bg-muted/50 flex flex-col gap-1 rounded-lg p-3">
          <dt class="text-muted-foreground text-sm">Gekoppeld aan</dt>
          <dd class="text-lg font-semibold" data-testid="link-player">{{ playerName ?? 'Nog niemand' }}</dd>
        </div>
        <div class="bg-muted/50 flex flex-col gap-1 rounded-lg p-3">
          <dt class="text-muted-foreground text-sm">Kop</dt>
          <dd class="flex items-center gap-2 text-lg font-semibold" data-testid="link-mode">
            <span :class="cn('size-3 shrink-0 rounded-full', mode.dot)" aria-hidden="true" />
            {{ mode.text }}
          </dd>
        </div>
      </dl>

      <form class="flex flex-col gap-3" novalidate data-testid="link-code-form" @submit.prevent="onSubmit">
        <FormField v-slot="{ componentField }" name="login_code">
          <FormItem>
            <FormLabel>{{ device.login_code ? 'Code wijzigen' : 'Code kiezen' }}</FormLabel>
            <div class="flex flex-wrap items-start gap-2">
              <FormControl>
                <Input
                  v-bind="componentField"
                  inputmode="numeric"
                  autocomplete="off"
                  maxlength="4"
                  placeholder="0000"
                  class="w-28 font-mono tracking-widest"
                  data-testid="link-code-input"
                  :disabled="disabled"
                />
              </FormControl>
              <Button type="submit" data-testid="link-code-save" :disabled="disabled">
                <Save aria-hidden="true" />
                <span v-text="form.isSubmitting.value ? 'Opslaan…' : 'Opslaan'" />
              </Button>
              <Button
                v-if="device.login_code"
                type="button"
                variant="ghost"
                data-testid="link-code-clear"
                :disabled="disabled"
                @click="clearCode"
              >
                <X aria-hidden="true" />
                Code wissen
              </Button>
            </div>
            <FormMessage />
          </FormItem>
        </FormField>
        <FormAlert v-if="formError" data-testid="link-code-error"><span v-text="formError" /></FormAlert>
      </form>

      <div class="flex flex-col gap-2">
        <p class="text-sm font-semibold">Spelerlink (de QR-code)</p>
        <div class="flex flex-wrap items-center gap-2">
          <code class="bg-muted/50 min-w-0 rounded-md px-2 py-1 font-mono text-sm break-all" data-testid="link-url">
            {{ playerUrl }}
          </code>
          <Button v-if="canCopy" variant="outline" size="sm" data-testid="link-url-copy" @click="copyLink">
            <Copy aria-hidden="true" />
            Kopiëren
          </Button>
          <Button as-child variant="outline" size="sm">
            <a :href="playerPath" target="_blank" rel="noopener" data-testid="link-url-open">
              <ExternalLink aria-hidden="true" />
              Openen
            </a>
          </Button>
        </div>
      </div>

      <div v-if="linked" class="flex flex-col gap-2">
        <div>
          <Button variant="destructive" data-testid="link-unlink" :disabled="disabled" @click="confirmUnlink = true">
            <Link2Off aria-hidden="true" />
            <span v-text="busy === 'unlink' ? 'Bezig…' : 'Ontkoppelen'" />
          </Button>
        </div>
        <p class="text-muted-foreground text-sm">
          De voortgang van de speler blijft bewaard. Met de code kan het kind opnieuw verbinden.
        </p>
      </div>

      <AlertDialog v-model:open="confirmUnlink">
        <AlertDialogContent data-testid="unlink-dialog">
          <AlertDialogHeader>
            <AlertDialogTitle>{{ device.name }} ontkoppelen?</AlertDialogTitle>
            <AlertDialogDescription>
              De kop wordt rood en de communicator zegt "Niet verbonden. Log in.". De code blijft staan.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel data-testid="unlink-cancel">Annuleren</AlertDialogCancel>
            <AlertDialogAction data-testid="unlink-confirm" @click="unlink">Ontkoppelen</AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </CardContent>
  </Card>
</template>
