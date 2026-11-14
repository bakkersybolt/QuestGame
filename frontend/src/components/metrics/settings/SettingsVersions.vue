<script setup lang="ts">
/** The versions of the game settings, newest first, with what changed and "Terugzetten". */
import { formatDateTime } from '@/components/outings/outingDisplay'
import { Button } from '@/components/ui/button'
import { formatSettingValue } from '@/composables/useGameSettings'
import type { GameSetting, GameSettingsVersion } from '@/types'

defineProps<{
  versions: GameSettingsVersion[]
  settingByKey: Map<string, GameSetting>
  restoring: number | null
}>()

const emit = defineEmits<{ restore: [version: number] }>()
</script>

<template>
  <div data-testid="settings-versions" class="flex flex-col gap-3">
    <p v-if="versions.length === 0" class="text-muted-foreground text-sm">
      Nog geen versies: alle instellingen staan op de standaard.
    </p>
    <ul v-else class="flex flex-col gap-3">
      <li
        v-for="v in versions"
        :key="v.version"
        data-testid="settings-version"
        class="bg-muted flex flex-col gap-2 rounded-lg p-3 sm:flex-row sm:items-start sm:justify-between"
      >
        <div class="flex flex-col gap-1 text-sm">
          <div class="font-semibold">
            Versie {{ v.version }}
            <span v-if="v.is_active" class="text-highlight ml-1">(actief)</span>
          </div>
          <div class="text-muted-foreground">
            {{ v.created_at ? formatDateTime(v.created_at) : '' }}<span v-if="v.note"> · {{ v.note }}</span>
          </div>
          <ul class="text-muted-foreground">
            <li v-for="change in v.changes" :key="change.key">
              {{ settingByKey.get(change.key)?.label ?? change.key }}:
              {{ formatSettingValue(change.before, settingByKey.get(change.key)?.unit ?? '') }} →
              {{ formatSettingValue(change.after, settingByKey.get(change.key)?.unit ?? '') }}
            </li>
          </ul>
        </div>
        <Button
          v-if="!v.is_active"
          variant="outline"
          size="sm"
          :data-testid="`restore-${v.version}`"
          :disabled="restoring !== null"
          @click="emit('restore', v.version)"
        >
          {{ restoring === v.version ? 'Terugzetten…' : 'Terugzetten' }}
        </Button>
      </li>
    </ul>
  </div>
</template>
