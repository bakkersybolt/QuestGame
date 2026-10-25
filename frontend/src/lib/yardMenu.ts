/**
 * The right-click menu of stap 2 Erf: on a feature (what can be done with it) or on an empty spot (add, paste,
 * undo, edit or move all). The ids are handled by `PlayAreaView`; `kind:<kind>` and `add:<kind>` carry a kind.
 */
import {
  CircleCheck,
  CircleHelp,
  ClipboardPaste,
  Copy,
  Lock,
  LockOpen,
  Move,
  PenLine,
  Plus,
  Shapes,
  Trash,
  Undo2,
  X,
} from '@lucide/vue'

import type { MapMenuItem } from '@/components/play-area/MapContextMenu.vue'
import { kindsWithSameGeometry, YARD_KINDS, YARD_PALETTE, type ShapeMode } from '@/lib/yard'
import type { YardFeature, YardKind } from '@/types'

/** "⌘" on a Mac, "Ctrl" elsewhere: for the shortcuts shown in the menu and the help line. */
export function modifierLabel(platform = typeof navigator === 'undefined' ? '' : navigator.platform): string {
  return /mac|iphone|ipad/i.test(platform) ? '⌘' : 'Ctrl'
}

export interface FeatureMenuState {
  /** The feature reshaped or moved on its own right now. */
  shape: { id: number; mode: ShapeMode } | null
  modifier: string
}

export function featureMenuItems(feature: YardFeature, state: FeatureMenuState): MapMenuItem[] {
  const own = state.shape?.id === feature.id ? state.shape.mode : null
  const isTree = feature.kind === 'tree'
  const kinds = kindsWithSameGeometry(feature.kind)
  const items: MapMenuItem[] = [
    {
      id: 'edit',
      label: own === 'edit' ? 'Stoppen met aanpassen' : isTree ? 'Kroon aanpassen' : 'Vorm aanpassen',
      icon: PenLine,
      disabled: feature.locked,
    },
    {
      id: 'move',
      label: own === 'move' ? 'Stoppen met verplaatsen' : 'Verplaatsen',
      icon: Move,
      disabled: feature.locked,
    },
    {
      id: 'lock',
      label: feature.locked ? 'Ontgrendelen' : 'Vergrendelen',
      icon: feature.locked ? LockOpen : Lock,
      shortcut: 'L',
    },
  ]
  if (kinds.length > 1) {
    items.push({
      id: 'kind',
      label: 'Soort wijzigen',
      icon: Shapes,
      separator: true,
      children: kinds.map((kind) => ({
        id: `kind:${kind}`,
        label: YARD_PALETTE[kind].label,
        icon: YARD_PALETTE[kind].icon,
        disabled: kind === feature.kind,
      })),
    })
  }
  items.push(
    {
      id: 'check',
      label: feature.needs_check ? 'Gecontroleerd' : 'Nog controleren',
      icon: feature.needs_check ? CircleCheck : CircleHelp,
      separator: kinds.length <= 1,
    },
    { id: 'copy', label: 'Kopiëren', icon: Copy, shortcut: `${state.modifier}+C`, separator: true },
    {
      id: 'delete',
      label: 'Verwijderen',
      icon: Trash,
      shortcut: 'Del',
      destructive: true,
      disabled: feature.locked,
    },
  )
  return items
}

export interface MapMenuState {
  canPaste: boolean
  canUndo: boolean
  /** Geoman's edit or drag mode for all features. */
  globalMode: ShapeMode | null
  /** A kind is chosen in the palette (placing or drawing). */
  placing: boolean
  modifier: string
}

export function mapMenuItems(state: MapMenuState): MapMenuItem[] {
  const items: MapMenuItem[] = []
  if (state.placing) items.push({ id: 'stop', label: 'Stoppen met tekenen', icon: X, shortcut: 'Esc' })
  items.push(
    {
      id: 'add',
      label: 'Hier toevoegen',
      icon: Plus,
      separator: state.placing,
      children: YARD_KINDS.map((kind: YardKind, index) => ({
        id: `add:${kind}`,
        label: YARD_PALETTE[kind].label,
        icon: YARD_PALETTE[kind].icon,
        separator: index > 0 && YARD_PALETTE[kind].geometry !== YARD_PALETTE[YARD_KINDS[index - 1]!].geometry,
      })),
    },
    {
      id: 'paste',
      label: 'Plakken',
      icon: ClipboardPaste,
      shortcut: `${state.modifier}+V`,
      disabled: !state.canPaste,
    },
    {
      id: 'undo',
      label: 'Ongedaan maken',
      icon: Undo2,
      shortcut: `${state.modifier}+Z`,
      disabled: !state.canUndo,
    },
    {
      id: 'all-edit',
      label: state.globalMode === 'edit' ? 'Stoppen met alles aanpassen' : 'Alle vormen aanpassen',
      icon: PenLine,
      separator: true,
    },
    {
      id: 'all-move',
      label: state.globalMode === 'move' ? 'Stoppen met alles verplaatsen' : 'Alles verplaatsen',
      icon: Move,
    },
  )
  return items
}
