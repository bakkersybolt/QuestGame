<script setup lang="ts">
/**
 * `/start`: for someone without a cookie on a player screen (login on). The player connects by scanning the QR
 * code on the communicator (#10); a small link "Beheer" goes to #1 for the admin.
 */
import { QrCode } from '@lucide/vue'
import { RouterLink } from 'vue-router'

import CommunicatorFigure from '@/components/player/CommunicatorFigure.vue'
</script>

<template>
  <section
    data-testid="start-view"
    class="bg-background text-foreground flex w-full flex-col items-center justify-center gap-8 p-6 text-center"
  >
    <div class="flex items-center gap-8">
      <CommunicatorFigure mode="unlinked" :size="110" />
      <QrCode class="text-highlight size-28" aria-hidden="true" />
    </div>
    <h1 class="font-heading text-highlight max-w-2xl text-3xl leading-tight font-black tracking-wide md:text-5xl">
      Scan de QR-code op je communicator
    </h1>
    <p class="text-muted-foreground max-w-xl text-lg leading-relaxed md:text-xl">
      De QR-code zit op de communicator. Scan hem met deze tablet; daarna tik je de 4 cijfers in die onder de schroefdop
      staan.
    </p>
    <RouterLink
      :to="{ name: 'login' }"
      class="text-muted-foreground text-sm underline underline-offset-4"
      data-testid="start-admin-link"
    >
      Beheer
    </RouterLink>
  </section>
</template>
