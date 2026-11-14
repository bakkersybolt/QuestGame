import { api } from '@/services/api'
import type {
  GameSettings,
  GameSettingsPreview,
  GameSettingsPreviewRequest,
  GameSettingsSaved,
  GameSettingsUpdate,
  GameSettingsVersion,
} from '@/types'

/**
 * Calls of `/api/v1/settings/game` (admin; see `backend/app/api/v1/endpoints/game_settings.py`). A value out of
 * range or an unknown key gives 422 with `loc` = `["body", "values", <key>]` (`useFormFeedback`).
 */

/** The active version (0 = the defaults) with every setting. */
export async function getGameSettings(): Promise<GameSettings> {
  return (await api.get<GameSettings>('/settings/game')).data
}

/** All versions, newest first, with the changes compared with the version before. */
export async function listGameSettingsVersions(): Promise<GameSettingsVersion[]> {
  return (await api.get<GameSettingsVersion[]>('/settings/game/versions')).data
}

/** "Proberen": all (or the chosen) outings again with these values, old against new; nothing is stored. */
export async function previewGameSettings(request: GameSettingsPreviewRequest): Promise<GameSettingsPreview> {
  return (await api.post<GameSettingsPreview>('/settings/game/preview', request)).data
}

/** "Opslaan": a new active version; `recalculate: 'all'` also calculates every closed outing again. */
export async function saveGameSettings(update: GameSettingsUpdate): Promise<GameSettingsSaved> {
  return (await api.put<GameSettingsSaved>('/settings/game', update)).data
}

/** "Terugzetten": the values of an old version as a new version; 404 = the version does not exist. */
export async function restoreGameSettingsVersion(version: number): Promise<GameSettingsSaved> {
  return (await api.post<GameSettingsSaved>(`/settings/game/versions/${version}/restore`)).data
}
