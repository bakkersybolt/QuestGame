import { computed, ref } from 'vue'

import { useApiError } from '@/composables/useApiError'
import {
  getGameSettings,
  listGameSettingsVersions,
  previewGameSettings,
  restoreGameSettingsVersion,
  saveGameSettings,
} from '@/services/gameSettings'
import type {
  GameSetting,
  GameSettingGroup,
  GameSettings,
  GameSettingsPreview,
  GameSettingsPreviewRequest,
  GameSettingsSaved,
  GameSettingsUpdate,
  GameSettingsVersion,
} from '@/types'

/** Dutch group titles, in the order of `09-metingen.md`. */
export const GROUP_LABELS: Readonly<Record<GameSettingGroup, string>> = {
  outdoor_score: 'Buiten-score',
  outings: 'Rondjes',
  runs: 'Renstukken',
  energy: 'Energie',
}

const GROUP_ORDER: readonly GameSettingGroup[] = ['outdoor_score', 'outings', 'runs', 'energy']

export const VERSION_GONE = 'Deze versie bestaat niet.'

export interface SettingGroupView {
  group: GameSettingGroup
  label: string
  settings: GameSetting[]
}

/** Format a setting value with its unit (decimal comma, like the rest of the admin screens). */
export function formatSettingValue(value: number, unit: string): string {
  const text = String(value).replace('.', ',')
  if (!unit) return text
  return unit === '%' ? `${text}%` : `${text} ${unit}`
}

/** "Kies een waarde van −100 tot −30 dBm." – the text for a value out of range (client and 422). */
export function rangeMessage(setting: Pick<GameSetting, 'min' | 'max' | 'unit'>): string {
  const unit = setting.unit ? (setting.unit === '%' ? '%' : ` ${setting.unit}`) : ''
  const fmt = (n: number) => String(n).replace('.', ',')
  return `Kies een waarde van ${fmt(setting.min)} tot ${fmt(setting.max)}${unit}.`
}

/**
 * State and calls of the tab Instellingen of #12. Loading errors become a toast; errors of "Proberen" and
 * "Opslaan" are thrown so the form can put them at the field (`useFormFeedback`).
 */
export function useGameSettings() {
  const { showError } = useApiError()

  const current = ref<GameSettings | null>(null)
  const versions = ref<GameSettingsVersion[]>([])
  const loading = ref(false)
  const previewing = ref(false)
  const preview = ref<GameSettingsPreview | null>(null)
  const saving = ref(false)
  const restoring = ref<number | null>(null)

  const groups = computed<SettingGroupView[]>(() => {
    const settings = current.value?.settings ?? []
    return GROUP_ORDER.map((group) => ({
      group,
      label: GROUP_LABELS[group],
      settings: settings.filter((s) => s.group === group),
    })).filter((g) => g.settings.length > 0)
  })

  const settingByKey = computed(() => new Map((current.value?.settings ?? []).map((s) => [s.key, s])))

  async function load(): Promise<void> {
    loading.value = true
    try {
      const [settings, list] = await Promise.all([getGameSettings(), listGameSettingsVersions()])
      current.value = settings
      versions.value = list
    } catch (error) {
      showError(error, 'De spelinstellingen konden niet worden geladen.')
    } finally {
      loading.value = false
    }
  }

  /** "Proberen"; throws an API error for the form. */
  async function runPreview(request: GameSettingsPreviewRequest): Promise<GameSettingsPreview> {
    previewing.value = true
    try {
      const result = await previewGameSettings(request)
      preview.value = result
      return result
    } finally {
      previewing.value = false
    }
  }

  function clearPreview(): void {
    preview.value = null
  }

  /** "Opslaan"; throws an API error for the form. Reloads the settings and versions afterwards. */
  async function save(update: GameSettingsUpdate): Promise<GameSettingsSaved> {
    saving.value = true
    try {
      const saved = await saveGameSettings(update)
      preview.value = null
      await load()
      return saved
    } finally {
      saving.value = false
    }
  }

  /** "Terugzetten": a toast on an error (404 = the version does not exist); null then. */
  async function restore(version: number): Promise<GameSettingsSaved | null> {
    restoring.value = version
    try {
      const saved = await restoreGameSettingsVersion(version)
      preview.value = null
      await load()
      return saved
    } catch (error) {
      showError(error, 'De versie kon niet worden teruggezet.', { 404: VERSION_GONE })
      return null
    } finally {
      restoring.value = null
    }
  }

  return {
    current,
    versions,
    groups,
    settingByKey,
    loading,
    previewing,
    preview,
    saving,
    restoring,
    load,
    runPreview,
    clearPreview,
    save,
    restore,
  }
}
