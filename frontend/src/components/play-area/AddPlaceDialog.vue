<script setup lang="ts">
/** The name of a new own place, after a click on the map in the mode "Plek toevoegen". */
import PlaceNameDialog from '@/components/play-area/PlaceNameDialog.vue'
import { PLAY_AREA_MESSAGES } from '@/composables/usePlayArea'

defineProps<{
  save: (name: string) => Promise<void>
}>()

const open = defineModel<boolean>('open', { required: true })
</script>

<template>
  <PlaceNameDialog
    v-model:open="open"
    title="Eigen plek toevoegen"
    description="Hoe heet deze plek? Die naam kan in het verhaal en de quests voorkomen."
    submit-label="Toevoegen"
    fallback="De plek kon niet worden toegevoegd."
    :messages="PLAY_AREA_MESSAGES.addPlace"
    :save="save"
  />
</template>
