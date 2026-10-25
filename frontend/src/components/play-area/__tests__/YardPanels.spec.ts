/** BoundaryControls, YardPalette and YardFeaturePanel: the small presentational parts of stap 1 and 2. */
import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import BoundaryControls from '@/components/play-area/BoundaryControls.vue'
import YardFeaturePanel from '@/components/play-area/YardFeaturePanel.vue'
import YardPalette from '@/components/play-area/YardPalette.vue'
import { yardFeatureCreated, yardFeatures } from '@/test/fixtures/playArea'

describe('BoundaryControls', () => {
  function mountControls(radius = 50, margin = 10) {
    return mount(BoundaryControls, { props: { radius, margin } })
  }

  it('shows radius, margin and where the warning starts', () => {
    const wrapper = mountControls()
    expect(wrapper.get('[data-testid=boundary-radius-value]').text()).toBe('50 m')
    expect(wrapper.get('[data-testid=boundary-margin-value]').text()).toBe('10 m')
    expect(wrapper.get('[data-testid=boundary-summary]').text()).toContain('Vanaf 40 m')
    expect(wrapper.get('[data-testid=boundary-radius]').attributes()).toMatchObject({ min: '20', max: '150' })
  })

  it('emits a new radius and keeps the margin smaller than the radius', async () => {
    const wrapper = mountControls(50, 30)
    await wrapper.get('[data-testid=boundary-radius]').setValue('25')
    expect(wrapper.emitted('update:radius')?.at(-1)).toEqual([25])
    expect(wrapper.emitted('update:margin')?.at(-1)).toEqual([24])
    await wrapper.setProps({ radius: 25, margin: 24 })
    expect(wrapper.get('[data-testid=boundary-margin]').attributes('max')).toBe('24')
  })

  it('emits a new margin', async () => {
    const wrapper = mountControls()
    await wrapper.get('[data-testid=boundary-margin]').setValue('15')
    expect(wrapper.emitted('update:margin')?.at(-1)).toEqual([15])
  })
})

describe('YardPalette', () => {
  it('shows all 15 kinds in three groups and toggles the chosen one', async () => {
    const wrapper = mount(YardPalette, { props: { modelValue: null } })
    expect(wrapper.findAll('[data-testid^=yard-palette-]').filter((b) => b.element.tagName === 'BUTTON')).toHaveLength(
      15,
    )
    expect(wrapper.text()).toContain('Punten')
    expect(wrapper.text()).toContain('Vlakken')
    await wrapper.get('[data-testid=yard-palette-hedge]').trigger('click')
    expect(wrapper.emitted('update:modelValue')).toEqual([['hedge']])
    await wrapper.setProps({ modelValue: 'hedge' })
    expect(wrapper.get('[data-testid=yard-palette-hedge]').attributes('aria-pressed')).toBe('true')
    expect(wrapper.get('[data-testid=yard-palette-hint]').text()).toContain('haag')
    await wrapper.get('[data-testid=yard-palette-hedge]').trigger('click')
    expect(wrapper.emitted('update:modelValue')?.at(-1)).toEqual([null])
  })
})

describe('YardFeaturePanel', () => {
  const path = yardFeatures.find((f) => f.kind === 'path')!

  it('offers only kinds with the same geometry', async () => {
    const wrapper = mount(YardFeaturePanel, { props: { feature: path } })
    const kinds = wrapper.findAll('[data-testid^=yard-feature-kind-]').map((b) => b.attributes('data-testid'))
    expect(kinds).toHaveLength(6)
    expect(kinds).not.toContain('yard-feature-kind-lawn')
    await wrapper.get('[data-testid=yard-feature-kind-hedge]').trigger('click')
    await wrapper.get(`[data-testid=yard-feature-kind-path]`).trigger('click')
    expect(wrapper.emitted('update')).toEqual([[{ kind: 'hedge' }]])
    expect(wrapper.find('[data-testid=yard-feature-crown]').exists()).toBe(false)
  })

  it('saves a changed label, and an empty label as null', async () => {
    const wrapper = mount(YardFeaturePanel, { props: { feature: { ...path, label: 'Pad' } } })
    const input = wrapper.get('[data-testid=yard-feature-label]')
    await input.setValue('  Tuinpad ')
    await input.trigger('blur')
    await input.setValue('')
    await input.trigger('keydown', { key: 'Enter' })
    expect(wrapper.emitted('update')).toEqual([[{ label: 'Tuinpad' }], [{ label: null }]])
  })

  it('saves the crown radius of a tree within the limits, and deletes', async () => {
    const wrapper = mount(YardFeaturePanel, { props: { feature: yardFeatureCreated } })
    const crown = wrapper.get('[data-testid=yard-feature-crown]')
    await crown.setValue('40')
    await crown.trigger('blur')
    expect(wrapper.emitted('update')).toEqual([[{ crown_radius_m: 15 }]])
    await wrapper.get('[data-testid=yard-feature-delete]').trigger('click')
    expect(wrapper.emitted('delete')).toHaveLength(1)
  })
})
