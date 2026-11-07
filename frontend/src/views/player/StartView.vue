<script setup lang="ts">
/**
 * `/start`: for someone without a cookie on a player screen. Placeholder of the sprint 5 foundation; track C
 * builds it ("Scan de QR-code op je communicator", with a small link "Beheer" to #1).
 */
import { RouterLink } from 'vue-router'
</script>

<template>
  <section data-testid="start-view" class="flex flex-1 flex-col items-center justify-center gap-4 p-6">
    <h1 class="font-heading text-highlight text-2xl font-bold">Scan de QR-code op je communicator</h1>
    <RouterLink :to="{ name: 'login' }" class="text-muted-foreground text-sm underline">Beheer</RouterLink>
  </section>
</template>
