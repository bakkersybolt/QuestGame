<script setup lang="ts">
/**
 * A metal plate of the communicator panel (`assets/brand/panel.css`) with screws in its corners: `all` four, `diagonal`
 * (top left and bottom right) or `left` (top left and bottom left). The content goes in the default slot.
 */
withDefaults(defineProps<{ screws?: 'all' | 'diagonal' | 'left'; as?: string }>(), {
  screws: 'all',
  as: 'div',
})
</script>

<template>
  <component :is="as" class="panel-plate">
    <span class="panel-screw top-2 left-2" aria-hidden="true" />
    <span v-if="screws === 'all'" class="panel-screw top-2 right-2" aria-hidden="true" />
    <span v-if="screws !== 'diagonal'" class="panel-screw bottom-2 left-2" aria-hidden="true" />
    <span v-if="screws !== 'left'" class="panel-screw right-2 bottom-2" aria-hidden="true" />
    <slot />
  </component>
</template>
