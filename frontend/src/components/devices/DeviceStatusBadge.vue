<script setup lang="ts">
/** Online/offline badge of a device. */
defineProps<{ online: boolean }>()
</script>

<template>
  <span
    data-testid="device-status"
    :class="[
      'inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium',
      online ? 'bg-success/10 text-success' : 'bg-muted text-muted-foreground',
    ]"
  >
    <span :class="['size-1.5 rounded-full', online ? 'bg-success' : 'bg-muted-foreground']" aria-hidden="true" />
    {{ online ? 'Online' : 'Offline' }}
  </span>
</template>
