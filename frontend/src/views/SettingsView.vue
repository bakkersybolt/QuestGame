<script setup lang="ts">
/**
 * #8 Instellingen (`/instellingen`, admin): name and age of the player (`GET`/`PUT /player`); energy, buddy and
 * when the onboarding was done, read only; "Onboarding opnieuw starten" (`POST /player/reset-onboarding`) after a
 * confirmation, to test stroom D again.
 */
import { toTypedSchema } from '@vee-validate/zod'
import { RotateCcw, Save } from '@lucide/vue'
import { useForm } from 'vee-validate'
import { computed, onMounted, ref } from 'vue'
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
import { apiErrorMessage, useApiError } from '@/composables/useApiError'
import { useFormFeedback } from '@/composables/useFormFeedback'
import { usePlayerStore } from '@/stores/player'
import type { GuardianElement, Player } from '@/types'

/** Same limits as `PlayerUpdate` in the backend: name 1–50, age 6–14 or empty. */
const NAME_MAX = 50
const AGE_MIN = 6
const AGE_MAX = 14
const ADMIN_ONLY = 'Dit mag alleen de beheerder'

const BUDDY_NAMES: Record<GuardianElement, string> = {
  fire: 'Vuur',
  wind: 'Wind',
  ice: 'IJs',
  water: 'Water',
}

const store = usePlayerStore()
const { showError } = useApiError()
const loading = ref(true)
const loadError = ref<string | null>(null)
const confirmReset = ref(false)
const resetting = ref(false)

const form = useForm({
  validationSchema: toTypedSchema(
    z.object({
      name: z.string().trim().min(1, 'Vul een naam in.').max(NAME_MAX, `Gebruik maximaal ${NAME_MAX} tekens.`),
      // A text field, so an empty field stays '' (a number field would give a number or '').
      age: z
        .string()
        .trim()
        .refine(
          (value) => value === '' || (/^\d+$/.test(value) && Number(value) >= AGE_MIN && Number(value) <= AGE_MAX),
          `Kies een leeftijd van ${AGE_MIN} tot ${AGE_MAX}, of laat het leeg.`,
        ),
    }),
  ),
  initialValues: { name: '', age: '' },
})
const { formError, submit } = useFormFeedback(form, {
  fallback: 'De instellingen konden niet worden opgeslagen.',
  messages: { 403: ADMIN_ONLY },
})

function fillForm(player: Player): void {
  form.resetForm({ values: { name: player.name, age: player.age === null ? '' : String(player.age) } })
}

const onSubmit = submit(async (values) => {
  const player = await store.save({ name: values.name, age: values.age === '' ? null : Number(values.age) })
  fillForm(player)
  toast.success('Instellingen opgeslagen.')
})

const player = computed(() => store.player)
const buddy = computed(() => (player.value?.buddy_element ? BUDDY_NAMES[player.value.buddy_element] : null))
const onboardedAt = computed(() =>
  player.value?.onboarded_at
    ? new Date(player.value.onboarded_at).toLocaleString('nl-NL', { dateStyle: 'long', timeStyle: 'short' })
    : null,
)

async function load(): Promise<void> {
  try {
    fillForm(await store.load())
  } catch (error) {
    loadError.value = apiErrorMessage(error, 'De instellingen konden niet worden geladen.', { 403: ADMIN_ONLY })
  } finally {
    loading.value = false
  }
}

async function resetOnboarding(): Promise<void> {
  confirmReset.value = false
  resetting.value = true
  try {
    fillForm(await store.resetOnboarding())
    toast.success('De onboarding begint opnieuw. De communicator is ontkoppeld.')
  } catch (error) {
    showError(error, 'De onboarding kon niet opnieuw worden gestart.', { 403: ADMIN_ONLY })
  } finally {
    resetting.value = false
  }
}

onMounted(load)
</script>

<template>
  <section data-testid="settings-view" class="mx-auto flex w-full max-w-2xl flex-col gap-6 py-2">
    <header class="flex flex-col gap-1">
      <h1 class="font-heading text-highlight text-2xl font-bold tracking-wide">Instellingen</h1>
      <p class="text-muted-foreground">De gegevens van de speler, die het verhaal gebruikt.</p>
    </header>

    <p v-if="loading" class="text-muted-foreground">Instellingen laden…</p>
    <FormAlert v-else-if="loadError || !player" data-testid="settings-load-error">{{ loadError }}</FormAlert>

    <template v-else>
      <Card>
        <CardHeader>
          <CardTitle>Speler</CardTitle>
          <CardDescription>De naam en leeftijd gebruikt het verhaal.</CardDescription>
        </CardHeader>
        <CardContent>
          <form class="flex flex-col gap-4" novalidate data-testid="player-form" @submit.prevent="onSubmit">
            <FormField v-slot="{ componentField }" name="name">
              <FormItem>
                <FormLabel>Naam</FormLabel>
                <FormControl>
                  <Input
                    v-bind="componentField"
                    autocomplete="off"
                    data-testid="player-name"
                    :maxlength="NAME_MAX"
                    :disabled="form.isSubmitting.value"
                  />
                </FormControl>
                <FormMessage />
              </FormItem>
            </FormField>
            <FormField v-slot="{ componentField }" name="age">
              <FormItem>
                <FormLabel>Leeftijd</FormLabel>
                <FormControl>
                  <Input
                    v-bind="componentField"
                    inputmode="numeric"
                    autocomplete="off"
                    class="w-24"
                    data-testid="player-age"
                    :disabled="form.isSubmitting.value"
                  />
                </FormControl>
                <p class="text-muted-foreground text-sm">Van {{ AGE_MIN }} tot {{ AGE_MAX }}, of leeg.</p>
                <FormMessage />
              </FormItem>
            </FormField>
            <FormAlert v-if="formError" data-testid="player-form-error"><span v-text="formError" /></FormAlert>
            <div>
              <Button type="submit" data-testid="player-save" :disabled="form.isSubmitting.value">
                <Save aria-hidden="true" />
                <span v-text="form.isSubmitting.value ? 'Opslaan…' : 'Opslaan'" />
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Voortgang</CardTitle>
          <CardDescription>Deze waarden verandert het spel zelf.</CardDescription>
        </CardHeader>
        <CardContent>
          <dl class="grid gap-3 sm:grid-cols-3">
            <div class="bg-muted/50 flex flex-col gap-1 rounded-lg p-3">
              <dt class="text-muted-foreground text-sm">Communicatie-energie</dt>
              <dd class="text-lg font-semibold" data-testid="player-energy">{{ player.comm_energy }}%</dd>
            </div>
            <div class="bg-muted/50 flex flex-col gap-1 rounded-lg p-3">
              <dt class="text-muted-foreground text-sm">Maatje</dt>
              <dd class="text-lg font-semibold" data-testid="player-buddy">{{ buddy ?? 'Nog geen' }}</dd>
            </div>
            <div class="bg-muted/50 flex flex-col gap-1 rounded-lg p-3">
              <dt class="text-muted-foreground text-sm">Onboarding gedaan op</dt>
              <dd class="text-lg font-semibold" data-testid="player-onboarded-at">{{ onboardedAt ?? 'Nog niet' }}</dd>
            </div>
          </dl>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Onboarding opnieuw starten</CardTitle>
          <CardDescription>
            Wist wachters, meters, berichten en opdrachten en ontkoppelt de communicator. De code blijft staan, zodat je
            de verbinding opnieuw kunt testen.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Button
            variant="destructive"
            data-testid="reset-onboarding"
            :disabled="resetting"
            @click="confirmReset = true"
          >
            <RotateCcw aria-hidden="true" />
            <span v-text="resetting ? 'Bezig…' : 'Onboarding opnieuw starten'" />
          </Button>
        </CardContent>
      </Card>

      <AlertDialog v-model:open="confirmReset">
        <AlertDialogContent data-testid="reset-onboarding-dialog">
          <AlertDialogHeader>
            <AlertDialogTitle>Onboarding opnieuw starten?</AlertDialogTitle>
            <AlertDialogDescription>
              De voortgang van {{ player.name }} gaat verloren: wachters, meters, berichten en opdrachten. De
              communicator wordt ontkoppeld en zegt weer "Niet verbonden. Log in.".
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel data-testid="reset-onboarding-cancel">Annuleren</AlertDialogCancel>
            <AlertDialogAction data-testid="reset-onboarding-confirm" @click="resetOnboarding">
              Opnieuw starten
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </template>
  </section>
</template>
