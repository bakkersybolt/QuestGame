<script setup lang="ts">
/**
 * #12 Metingen, tab Instellingen (sprint 6b, plak 34–35): the game settings per group with "Proberen" (old against
 * new, emitted as `preview` for the timeline; `null` clears it), "Opslaan" with a note and the recalculate choice,
 * and the versions with "Terugzetten". A value out of range is refused at the field (client and 422).
 */
import { toTypedSchema } from '@vee-validate/zod'
import { useForm } from 'vee-validate'
import { toast } from 'vue-sonner'
import { computed, onMounted, ref, watch } from 'vue'
import { z } from 'zod'

import FormAlert from '@/components/common/FormAlert.vue'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { FormControl, FormDescription, FormField, FormItem, FormLabel, FormMessage } from '@/components/ui/form'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { formatSettingValue, rangeMessage, useGameSettings } from '@/composables/useGameSettings'
import { useFormFeedback, validationIssues } from '@/composables/useFormFeedback'
import type { GameSettingsPreview, GameSettingsUpdate, GameSettingsValues } from '@/types'

import PreviewTable from './PreviewTable.vue'
import SettingsVersions from './SettingsVersions.vue'

const NOTE_MAX = 200

const emit = defineEmits<{ preview: [preview: GameSettingsPreview | null] }>()

const settings = useGameSettings()
const { current, groups, settingByKey } = settings

const schema = computed(() => {
  const shape: Record<string, z.ZodType<number>> = {}
  for (const s of current.value?.settings ?? []) {
    const message = rangeMessage(s)
    shape[s.key] = z.coerce
      .number({ message: 'Vul een getal in.' })
      .refine((n) => Number.isFinite(n) && n >= s.min && n <= s.max, message)
  }
  return toTypedSchema(
    z.object({
      values: z.object(shape),
      note: z.string().trim().max(NOTE_MAX, `Gebruik maximaal ${NOTE_MAX} tekens.`).optional(),
    }),
  )
})

const form = useForm<{ values: Record<string, number>; note?: string }>({
  validationSchema: schema,
  initialValues: { values: {}, note: '' },
})
const { formError, submit, clearError } = useFormFeedback(form, {
  fallback: 'De spelinstellingen konden niet worden verwerkt.',
})

const recalculate = ref<GameSettingsUpdate['recalculate']>('none')
const periodFrom = ref('')
const periodTo = ref('')

function resetToCurrent(): void {
  const values: Record<string, number> = {}
  for (const s of current.value?.settings ?? []) values[s.key] = s.value
  form.resetForm({ values: { values, note: '' } })
  clearError()
}

watch(current, resetToCurrent)

// Changed values make the preview stale: clear it (also for the timeline).
watch(
  () => JSON.stringify(form.values.values),
  () => {
    if (!settings.preview.value) return
    settings.clearPreview()
    emit('preview', null)
  },
)

onMounted(settings.load)

/** A 422 on `values.<key>` gets the range text of its definition; other errors go to `useFormFeedback`. */
function rethrowUnlessRange(error: unknown): void {
  const issues = validationIssues(error)
  const valueIssues = (issues ?? []).filter((i) => i.loc[0] === 'body' && i.loc[1] === 'values')
  if (!issues || issues.length === 0 || valueIssues.length !== issues.length) throw error
  for (const issue of valueIssues) {
    const key = String(issue.loc[2] ?? '')
    const def = settingByKey.value.get(key)
    form.setFieldError(`values.${key}`, def ? rangeMessage(def) : 'Deze instelling bestaat niet.')
  }
}

function dayStart(date: string, addDays = 0): string | null {
  if (!date) return null
  const d = new Date(`${date}T00:00`)
  d.setDate(d.getDate() + addDays)
  return d.toISOString()
}

const onPreview = submit(async (values) => {
  try {
    const result = await settings.runPreview({
      values: values.values as GameSettingsValues,
      from: dayStart(periodFrom.value),
      to: dayStart(periodTo.value, 1),
    })
    emit('preview', result)
  } catch (error) {
    rethrowUnlessRange(error)
  }
})

const onSave = submit(async (values) => {
  try {
    const saved = await settings.save({
      values: values.values as GameSettingsValues,
      note: values.note ? values.note : null,
      recalculate: recalculate.value,
    })
    emit('preview', null)
    const extra =
      recalculate.value === 'all'
        ? ` ${saved.recalculated} rondje(s) opnieuw berekend` +
          (saved.skipped_receiving > 0 ? `, ${saved.skipped_receiving} overgeslagen.` : '.')
        : ''
    toast.success(`Versie ${saved.version} opgeslagen.${extra}`)
  } catch (error) {
    rethrowUnlessRange(error)
  }
})

async function onRestore(version: number): Promise<void> {
  const saved = await settings.restore(version)
  if (!saved) return
  emit('preview', null)
  toast.success(`Versie ${version} teruggezet als versie ${saved.version}.`)
}

const busy = computed(() => settings.previewing.value || settings.saving.value)
</script>

<template>
  <div data-testid="game-settings-panel" class="flex flex-col gap-4">
    <p v-if="settings.loading.value && !current" class="text-muted-foreground text-sm">Instellingen laden…</p>
    <form v-if="current" class="flex flex-col gap-4" novalidate @submit.prevent="onSave">
      <p class="text-muted-foreground text-sm" data-testid="active-version">
        Actief: versie {{ current.version }}<span v-if="current.version === 0"> (standaarden)</span
        ><span v-if="current.note"> · {{ current.note }}</span>
      </p>
      <Card v-for="group in groups" :key="group.group" :data-testid="`settings-group-${group.group}`">
        <CardHeader>
          <CardTitle>{{ group.label }}</CardTitle>
        </CardHeader>
        <CardContent class="grid gap-4 md:grid-cols-2">
          <FormField v-for="s in group.settings" :key="s.key" v-slot="{ componentField }" :name="`values.${s.key}`">
            <FormItem>
              <FormLabel>{{ s.label }}</FormLabel>
              <div class="flex items-center gap-2">
                <FormControl>
                  <Input
                    v-bind="componentField"
                    type="number"
                    :step="s.step"
                    :min="s.min"
                    :max="s.max"
                    :data-testid="`setting-${s.key}`"
                    :disabled="busy"
                    class="w-32"
                  />
                </FormControl>
                <span class="text-muted-foreground text-sm">{{ s.unit }}</span>
              </div>
              <FormDescription>
                {{ s.help }} Standaard {{ formatSettingValue(s.default, s.unit) }}; bereik
                {{ formatSettingValue(s.min, '') }} tot {{ formatSettingValue(s.max, s.unit) }}.
              </FormDescription>
              <FormMessage />
            </FormItem>
          </FormField>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Proberen</CardTitle>
          <CardDescription>
            Bereken de rondjes opnieuw met deze waarden, zonder iets op te slaan. Laat de periode leeg voor alle
            rondjes.
          </CardDescription>
        </CardHeader>
        <CardContent class="flex flex-col gap-4">
          <div class="flex flex-wrap items-end gap-4">
            <div class="flex flex-col gap-1">
              <Label for="preview-from">Van</Label>
              <Input id="preview-from" v-model="periodFrom" type="date" data-testid="preview-from" class="w-44" />
            </div>
            <div class="flex flex-col gap-1">
              <Label for="preview-to">Tot en met</Label>
              <Input id="preview-to" v-model="periodTo" type="date" data-testid="preview-to" class="w-44" />
            </div>
            <Button type="button" variant="outline" data-testid="preview-button" :disabled="busy" @click="onPreview">
              {{ settings.previewing.value ? 'Bezig met proberen…' : 'Proberen' }}
            </Button>
          </div>
          <p v-if="settings.previewing.value" class="text-muted-foreground text-sm" data-testid="preview-progress">
            Alle rondjes worden opnieuw berekend. Dit kan even duren.
          </p>
          <PreviewTable v-else-if="settings.preview.value" :preview="settings.preview.value" />
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Opslaan</CardTitle>
          <CardDescription>Opslaan maakt een nieuwe versie; oude versies blijven bewaard.</CardDescription>
        </CardHeader>
        <CardContent class="flex flex-col gap-4">
          <FormField v-slot="{ componentField }" name="note">
            <FormItem>
              <FormLabel>Notitie</FormLabel>
              <FormControl>
                <Input
                  v-bind="componentField"
                  placeholder="bijv. wifi-grens naar −75"
                  data-testid="settings-note"
                  :disabled="busy"
                />
              </FormControl>
              <FormMessage />
            </FormItem>
          </FormField>
          <fieldset class="flex flex-col gap-2 text-sm">
            <legend class="mb-1 font-medium">Bestaande rondjes</legend>
            <label class="flex items-center gap-2">
              <input v-model="recalculate" type="radio" value="none" data-testid="recalculate-none" />
              Alleen nieuwe rondjes
            </label>
            <label class="flex items-center gap-2">
              <input v-model="recalculate" type="radio" value="all" data-testid="recalculate-all" />
              Ook alle bestaande rondjes opnieuw berekenen (de energie verandert niet)
            </label>
          </fieldset>
          <FormAlert v-if="formError">{{ formError }}</FormAlert>
          <div>
            <Button type="submit" data-testid="save-button" :disabled="busy">
              {{ settings.saving.value ? 'Opslaan…' : 'Opslaan' }}
            </Button>
          </div>
        </CardContent>
      </Card>
    </form>

    <Card v-if="current">
      <CardHeader>
        <CardTitle>Versies</CardTitle>
      </CardHeader>
      <CardContent>
        <SettingsVersions
          :versions="settings.versions.value"
          :setting-by-key="settingByKey"
          :restoring="settings.restoring.value"
          @restore="onRestore"
        />
      </CardContent>
    </Card>
  </div>
</template>
