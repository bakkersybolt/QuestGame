/**
 * Stand-in for `@unovis/vue` in component tests: unovis draws with canvas and SVG measuring, which jsdom lacks.
 * Every component renders a plain `<div>` with its slot; check the data through your own attributes (e.g.
 * `data-points` in `LiveChart.vue`). Use it as the module mock:
 *
 * ```ts
 * vi.mock('@unovis/vue', () => import('@/test/unovisStub'))
 * ```
 */
import { defineComponent, h } from 'vue'

const stub = defineComponent({
  inheritAttrs: false,
  setup:
    (_, { slots }) =>
    () =>
      h('div', slots.default?.()),
})

export const VisXYContainer = stub
export const VisSingleContainer = stub
export const VisLine = stub
export const VisArea = stub
export const VisStackedBar = stub
export const VisGroupedBar = stub
export const VisScatter = stub
export const VisAxis = stub
export const VisTooltip = stub
export const VisCrosshair = stub
export const VisBulletLegend = stub
