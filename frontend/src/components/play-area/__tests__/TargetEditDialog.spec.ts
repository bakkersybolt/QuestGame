import { DOMWrapper, mount } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import TargetEditDialog from '@/components/play-area/TargetEditDialog.vue'
import { meenscharwegTargets } from '@/test/fixtures/playArea'
import { settle } from '@/test/helpers'
import type { Place, PlaceUpdate } from '@/types'

const place = meenscharwegTargets[0]!

/** Dialogs are teleported to the body. */
function body(selector: string): DOMWrapper<HTMLElement> {
  const element = document.body.querySelector<HTMLElement>(selector)
  if (!element) throw new Error(`${selector} not found`)
  return new DOMWrapper(element)
}

async function open(save: (place: Place, update: PlaceUpdate) => Promise<void>) {
  const wrapper = mount(TargetEditDialog, { props: { open: true, place, save }, attachTo: document.body })
  await settle()
  return wrapper
}

async function submit(): Promise<void> {
  await body('[data-testid=target-edit-dialog] form').trigger('submit')
  await settle()
}

describe('TargetEditDialog', () => {
  beforeEach(() => {
    document.body.innerHTML = ''
  })

  it('saves only the changed fields', async () => {
    const save = vi.fn().mockResolvedValue(undefined)
    const wrapper = await open(save)
    expect((body('[data-testid=target-name-input]').element as HTMLInputElement).value).toBe(place.name)
    await body('[data-testid=target-name-input]').setValue('Het tuinhuis')
    await body('[data-testid=target-kind-select]').setValue('bench')
    await submit()
    expect(save).toHaveBeenCalledWith(place, { name: 'Het tuinhuis', kind: 'bench' })
    expect(wrapper.emitted('update:open')?.at(-1)).toEqual([false])
    wrapper.unmount()
  })

  it('refuses an empty name', async () => {
    const save = vi.fn()
    const wrapper = await open(save)
    await body('[data-testid=target-name-input]').setValue('  ')
    await submit()
    expect(save).not.toHaveBeenCalled()
    expect(document.body.textContent).toContain('Geef het doel een naam.')
    wrapper.unmount()
  })

  it('closes without a request when nothing changed', async () => {
    const save = vi.fn()
    const wrapper = await open(save)
    await submit()
    expect(save).not.toHaveBeenCalled()
    expect(wrapper.emitted('update:open')?.at(-1)).toEqual([false])
    wrapper.unmount()
  })
})
