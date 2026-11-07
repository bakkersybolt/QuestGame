<script setup lang="ts">
/**
 * The video screen "Beeldbericht" on #2. `idle`: still noise with "Geen beeld". `call`: the noise crackles (~3 s
 * during the first contact) with the call text ("Beeldoproep van Wian… verbinding verbroken"). `broken`: the call
 * text stands still on calm noise (after the call, or at once with `prefers-reduced-motion`).
 */
import { VideoOff } from '@lucide/vue'

defineProps<{ mode: 'idle' | 'call' | 'broken'; text?: string | null }>()
</script>

<template>
  <div
    class="bg-background border-accent/60 relative h-52 shrink-0 overflow-hidden rounded-2xl border-2"
    data-testid="console-video"
    :data-mode="mode"
  >
    <svg
      class="absolute inset-0 size-full"
      :class="mode === 'call' ? 'crackle opacity-70' : 'opacity-30'"
      aria-hidden="true"
    >
      <filter id="console-noise">
        <feTurbulence type="fractalNoise" baseFrequency="1.2" numOctaves="2" seed="4">
          <animate
            v-if="mode === 'call'"
            attributeName="seed"
            values="1;2;3;4;5;6;7;8"
            dur="0.4s"
            repeatCount="indefinite"
          />
        </feTurbulence>
        <feColorMatrix type="saturate" values="0" />
      </filter>
      <rect width="100%" height="100%" filter="url(#console-noise)" />
    </svg>
    <div class="absolute inset-0 flex flex-col items-center justify-center gap-2 px-4 text-center">
      <VideoOff class="text-muted-foreground size-12" aria-hidden="true" />
      <p v-if="mode === 'idle'" class="text-muted-foreground text-xl font-extrabold">Geen beeld</p>
      <p
        v-else
        class="bg-background/80 rounded-lg px-3 py-1 text-xl font-extrabold"
        role="status"
        data-testid="console-video-call"
      >
        {{ text }}
      </p>
    </div>
    <p class="text-muted-foreground absolute top-3 left-4 text-base font-extrabold">Beeldbericht</p>
  </div>
</template>

<style scoped>
@keyframes crackle {
  0%,
  100% {
    opacity: 0.7;
  }
  30% {
    opacity: 0.35;
  }
  60% {
    opacity: 0.85;
  }
}
.crackle {
  animation: crackle 0.3s steps(3) infinite;
}
@media (prefers-reduced-motion: reduce) {
  .crackle {
    animation: none;
  }
}
</style>
