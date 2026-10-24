<script setup lang="ts">
/**
 * A dialog with one field, the name of a place (1–100 characters, checked in the form). Used for a new own
 * place (`AddPlaceDialog`) and for renaming. `save` throws an API error; that goes to the field or the FormAlert.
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
import { PLACE_NAME_MAX } from '@/lib/places'

const props = defineProps<{
  title: string
  description: string
  submitLabel: string
  /** What failed, for an error without its own text (see `apiErrorMessage`). */
  fallback: string
  messages?: ApiErrorMessages
  initialName?: string
  save: (name: string) => Promise<void>
}>()

const open = defineModel<boolean>('open', { required: true })

const form = useForm({
  validationSchema: toTypedSchema(
    z.object({
      name: z
        .string()
        .trim()
        .min(1, 'Geef de plek een naam.')
        .max(PLACE_NAME_MAX, `Gebruik maximaal ${PLACE_NAME_MAX} tekens.`),
    }),
  ),
  initialValues: { name: '' },
})
const { formError, submit, clearError } = useFormFeedback(form, {
  fallback: props.fallback,
  messages: props.messages,
})
const saving = ref(false)

watch(
  open,
  (isOpen) => {
    if (!isOpen) return
    form.resetForm({ values: { name: props.initialName ?? '' } })
    clearError()
  },
  { immediate: true },
)

const onSubmit = submit(async (values) => {
  saving.value = true
  try {
    await props.save(values.name)
    open.value = false
  } finally {
    saving.value = false
  }
})
</script>

<template>
  <Dialog v-model:open="open">
    <DialogContent data-testid="place-name-dialog">
      <DialogHeader>
        <DialogTitle>{{ title }}</DialogTitle>
        <DialogDescription>{{ description }}</DialogDescription>
      </DialogHeader>
      <form class="flex flex-col gap-4" novalidate @submit.prevent="onSubmit">
        <FormField v-slot="{ componentField }" name="name">
          <FormItem>
            <FormLabel>Naam</FormLabel>
            <FormControl>
              <Input
                v-bind="componentField"
                data-testid="place-name-input"
                placeholder="Bijvoorbeeld: de grote eik"
                :disabled="saving"
              />
            </FormControl>
            <FormMessage />
          </FormItem>
        </FormField>
        <FormAlert v-if="formError">{{ formError }}</FormAlert>
        <DialogFooter>
          <Button type="button" variant="outline" :disabled="saving" @click="open = false">Annuleren</Button>
          <Button type="submit" data-testid="place-name-submit" :disabled="saving">
            {{ saving ? 'Opslaan…' : submitLabel }}
          </Button>
        </DialogFooter>
      </form>
    </DialogContent>
  </Dialog>
</template>
