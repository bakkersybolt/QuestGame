<script setup lang="ts">
/**
 * Rename a target or change its kind. `save` gets only the changed fields (`PlaceUpdate`) and throws an API error;
 * that goes to the field or the FormAlert (`messages`: `PLAY_AREA_MESSAGES.renamePlace`/`changePlaceKind`).
 * The kind uses a native <select>: shadcn `select` is not installed yet (see the phase report).
 */
import { toTypedSchema } from '@vee-validate/zod'
import { useForm } from 'vee-validate'
import { ref, watch } from 'vue'
import { z } from 'zod'

import FormAlert from '@/components/common/FormAlert.vue'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { FormControl, FormField, FormItem, FormLabel, FormMessage } from '@/components/ui/form'
import { Input } from '@/components/ui/input'
import type { ApiErrorMessages } from '@/composables/useApiError'
import { useFormFeedback } from '@/composables/useFormFeedback'
import { PLACE_KIND_LABELS, PLACE_NAME_MAX } from '@/lib/places'
import type { Place, PlaceKind, PlaceUpdate } from '@/types'

const props = defineProps<{
  place: Place | null
  messages?: ApiErrorMessages
  save: (place: Place, update: PlaceUpdate) => Promise<void>
}>()

const open = defineModel<boolean>('open', { required: true })

const kinds = Object.entries(PLACE_KIND_LABELS)
  .map(([value, label]) => ({ value: value as PlaceKind, label }))
  .sort((a, b) => a.label.localeCompare(b.label, 'nl'))
const kindValues = kinds.map((k) => k.value) as [PlaceKind, ...PlaceKind[]]

const form = useForm({
  validationSchema: toTypedSchema(
    z.object({
      name: z
        .string()
        .trim()
        .min(1, 'Geef het doel een naam.')
        .max(PLACE_NAME_MAX, `Gebruik maximaal ${PLACE_NAME_MAX} tekens.`),
      kind: z.enum(kindValues),
    }),
  ),
  initialValues: { name: '', kind: 'custom' as PlaceKind },
})
const { formError, submit, clearError } = useFormFeedback(form, {
  fallback: 'Het doel kon niet worden gewijzigd.',
  messages: props.messages,
})
const saving = ref(false)

watch(
  open,
  (isOpen) => {
    if (!isOpen || !props.place) return
    form.resetForm({ values: { name: props.place.name, kind: props.place.kind } })
    clearError()
  },
  { immediate: true },
)

const onSubmit = submit(async (values) => {
  const place = props.place
  if (!place) return
  const update: PlaceUpdate = {}
  if (values.name !== place.name) update.name = values.name
  if (values.kind !== place.kind) update.kind = values.kind
  if (Object.keys(update).length === 0) {
    open.value = false
    return
  }
  saving.value = true
  try {
    await props.save(place, update)
    open.value = false
  } finally {
    saving.value = false
  }
})
</script>

<template>
  <Dialog v-model:open="open">
    <DialogContent data-testid="target-edit-dialog">
      <DialogHeader>
        <DialogTitle>Doel wijzigen</DialogTitle>
        <DialogDescription>Geef het doel een andere naam of soort.</DialogDescription>
      </DialogHeader>
      <form class="flex flex-col gap-4" novalidate @submit.prevent="onSubmit">
        <FormField v-slot="{ componentField }" name="name">
          <FormItem>
            <FormLabel>Naam</FormLabel>
            <FormControl>
              <Input v-bind="componentField" data-testid="target-name-input" :disabled="saving" />
            </FormControl>
            <FormMessage />
          </FormItem>
        </FormField>
        <FormField v-slot="{ field }" name="kind">
          <FormItem>
            <FormLabel>Soort</FormLabel>
            <FormControl>
              <select
                v-bind="field"
                data-testid="target-kind-select"
                :disabled="saving"
                class="border-input bg-background focus-visible:ring-ring h-9 w-full rounded-md border px-3 text-sm focus-visible:ring-2 focus-visible:outline-none"
              >
                <option v-for="kind in kinds" :key="kind.value" :value="kind.value">{{ kind.label }}</option>
              </select>
            </FormControl>
            <FormMessage />
          </FormItem>
        </FormField>
        <FormAlert v-if="formError">{{ formError }}</FormAlert>
        <DialogFooter>
          <Button type="button" variant="outline" :disabled="saving" @click="open = false">Annuleren</Button>
          <Button type="submit" data-testid="target-edit-submit" :disabled="saving">
            {{ saving ? 'Opslaan…' : 'Opslaan' }}
          </Button>
        </DialogFooter>
      </form>
    </DialogContent>
  </Dialog>
</template>
