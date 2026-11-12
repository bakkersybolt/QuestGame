<script setup lang="ts">
/**
 * The video screen "Beeldbericht" on #2. `idle`: still noise with "Geen beeld". `call`: the noise crackles (~3 s
 * during the first contact) with the call text ("Beeldoproep van Wian… verbinding verbroken"). `broken`: the call
 * text stands still on calm noise (after the call, or at once with `prefers-reduced-motion`). Panel style: a screen
 * in a bezel with screws, amber terminal letters (sketch 3b).
 */
defineProps<{ mode: 'idle' | 'call' | 'broken'; text?: string | null }>()
</script>

<template>
  <div class="panel-bezel h-56 shrink-0 p-3" data-testid="console-video" :data-mode="mode">
    <span class="panel-screw top-2.5 left-2.5" aria-hidden="true" />
    <span class="panel-screw top-2.5 right-2.5" aria-hidden="true" />
    <span class="panel-screw bottom-2.5 left-2.5" aria-hidden="true" />
    <span class="panel-screw right-2.5 bottom-2.5" aria-hidden="true" />
    <div class="panel-glass mx-auto size-full max-w-[35rem]">
      <svg
        class="absolute inset-0 size-full"
        :class="mode === 'call' ? 'crackle opacity-60' : 'opacity-25'"
        aria-hidden="true"
      >
        <filter id="console-noise">
          <feTurbulence type="fractalNoise" baseFrequency="1.3" numOctaves="2" seed="5">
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
      <div v-if="mode === 'call'" class="call-glow panel-flash absolute inset-0" aria-hidden="true" />
      <p class="panel-screen-amber panel-screen-amber-dim absolute top-2.5 left-3 text-base">● BEELDBERICHT</p>
      <div class="absolute inset-x-0 bottom-4 flex justify-center px-4 text-center">
        <p v-if="mode === 'idle'" class="panel-screen-amber panel-screen-amber-dim text-xl">GEEN BEELD</p>
        <p
          v-else
          class="panel-screen-amber caption px-3 py-1 text-xl uppercase"
          role="status"
          data-testid="console-video-call"
        >
          {{ text }}
        </p>
      </div>
    </div>
  </div>
</template>

<style scoped>
.caption {
  background: rgb(0 0 0 / 0.75);
}
.call-glow {
  background: radial-gradient(38% 55% at 50% 48%, rgb(185 140 234 / 0.6), rgb(96 67 141 / 0) 72%);
}
@keyframes crackle {
  0%,
  100% {
    opacity: 0.6;
  }
  30% {
    opacity: 0.3;
  }
  60% {
    opacity: 0.75;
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
