<script setup lang="ts">
/** The gear menu "Beheer" (from 768 px): the admin screens, the theme switch and "Uitloggen". */
import { LogOut, Moon, Settings, Sun } from '@lucide/vue'
import { RouterLink } from 'vue-router'

import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { useTheme } from '@/composables/useTheme'
import { cn } from '@/lib/utils'

import { adminLinks, useNavigation } from './useNavigation'

const { isActive, canLogout, logout } = useNavigation()
const { isDark, toggle } = useTheme()
</script>

<template>
  <DropdownMenu>
    <DropdownMenuTrigger as-child>
      <Button variant="ghost" size="icon" data-testid="nav-admin-menu" aria-label="Beheer" title="Beheer">
        <Settings aria-hidden="true" />
      </Button>
    </DropdownMenuTrigger>
    <DropdownMenuContent align="end" class="w-56">
      <DropdownMenuLabel class="font-heading text-highlight">Beheer</DropdownMenuLabel>
      <DropdownMenuItem v-for="link in adminLinks" :key="link.name" as-child>
        <RouterLink
          :to="{ name: link.name }"
          :data-testid="`nav-admin-${link.name}`"
          :class="cn('text-sm', isActive(link) && 'font-semibold')"
        >
          {{ link.label }}
        </RouterLink>
      </DropdownMenuItem>
      <DropdownMenuSeparator />
      <DropdownMenuItem data-testid="nav-theme-toggle" @select="toggle">
        <Sun v-if="isDark" aria-hidden="true" />
        <Moon v-else aria-hidden="true" />
        {{ isDark ? 'Licht thema' : 'Donker thema' }}
      </DropdownMenuItem>
      <DropdownMenuItem v-if="canLogout" data-testid="nav-logout" @select="logout">
        <LogOut aria-hidden="true" />
        Uitloggen
      </DropdownMenuItem>
    </DropdownMenuContent>
  </DropdownMenu>
</template>
