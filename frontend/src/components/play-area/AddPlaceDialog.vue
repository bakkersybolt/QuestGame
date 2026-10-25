<script setup lang="ts">
/**
 * A new own target, after a click on the map in the mode "Doel toevoegen": a name (1–100 characters, checked in
 * the form) and a kind (06-schermen: "een soort en een naam"). `save` throws an API error; that goes to the field
 * or the FormAlert with the texts of `PLAY_AREA_MESSAGES.addPlace`.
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
import { useFormFeedback } from '@/composables/useFormFeedback'
import { PLAY_AREA_MESSAGES } from '@/composables/usePlayArea'
import { PLACE_KIND_OPTIONS as kinds, PLACE_KIND_VALUES, PLACE_NAME_MAX } from '@/lib/places'
import type { PlaceKind } from '@/types'

const props = defineProps<{
  save: (name: string, kind: PlaceKind) => Promise<void>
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
      kind: z.enum(PLACE_KIND_VALUES),
    }),
  ),
  initialValues: { name: '', kind: 'custom' as PlaceKind },
})
const { formError, submit, clearError } = useFormFeedback(form, {
  fallback: 'De plek kon niet worden toegevoegd.',
  messages: PLAY_AREA_MESSAGES.addPlace,
})
const saving = ref(false)

watch(
  open,
  (isOpen) => {
    if (!isOpen) return
    form.resetForm({ values: { name: '', kind: 'custom' } })
    clearError()
  },
  { immediate: true },
)

const onSubmit = submit(async (values) => {
  saving.value = true
  try {
    await props.save(values.name, values.kind)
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
        <DialogTitle>Eigen doel toevoegen</DialogTitle>
        <DialogDescription>Hoe heet deze plek? Die naam kan in het verhaal en de quests voorkomen.</DialogDescription>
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
        <FormField v-slot="{ field }" name="kind">
          <FormItem>
            <FormLabel>Soort</FormLabel>
            <FormControl>
              <select
                v-bind="field"
                data-testid="place-kind-select"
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
          <Button type="submit" data-testid="place-name-submit" :disabled="saving">
            {{ saving ? 'Opslaan…' : 'Toevoegen' }}
          </Button>
        </DialogFooter>
      </form>
    </DialogContent>
  </Dialog>
</template>
