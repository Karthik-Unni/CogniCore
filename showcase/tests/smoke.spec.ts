import { expect, test, type Page } from '@playwright/test'

function trackErrors(page: Page) {
  const consoleErrors: string[] = []
  const pageErrors: string[] = []

  page.on('console', (message) => {
    if (message.type() === 'error') {
      consoleErrors.push(message.text())
    }
  })

  page.on('pageerror', (error) => {
    pageErrors.push(error.message)
  })

  return { consoleErrors, pageErrors }
}

test('renders one WebGL canvas, fits viewport, supports keyboard controls, and cleans up on unmount', async ({
  page,
}, testInfo) => {
  const { consoleErrors, pageErrors } = trackErrors(page)

  await page.addInitScript(() => {
    const tracker = {
      liveContexts: 0,
      maxLiveContexts: 0,
    }
    Object.defineProperty(window, '__cognicoreWebGLTracker', {
      value: tracker,
      configurable: true,
    })

    const originalGetContext = HTMLCanvasElement.prototype.getContext
    HTMLCanvasElement.prototype.getContext = function patchedGetContext(
      this: HTMLCanvasElement,
      contextId: string,
      options?: unknown,
    ) {
      const ctx = originalGetContext.call(this, contextId as 'webgl2', options as WebGLContextAttributes)
      if (ctx && (contextId === 'webgl2' || contextId === 'webgl')) {
        tracker.liveContexts += 1
        if (tracker.liveContexts > tracker.maxLiveContexts) {
          tracker.maxLiveContexts = tracker.liveContexts
        }

        const originalGetExtension = (ctx as WebGLRenderingContext).getExtension?.bind(ctx)
        if (originalGetExtension) {
          let lost = false
          ;(ctx as WebGLRenderingContext).getExtension = ((name: string) => {
            const ext = originalGetExtension(name)
            if (name === 'WEBGL_lose_context' && ext) {
              const originalLoseContext = ext.loseContext.bind(ext)
              return new Proxy(ext, {
                get(target, prop, receiver) {
                  if (prop === 'loseContext') {
                    return () => {
                      if (!lost) {
                        lost = true
                        tracker.liveContexts = Math.max(0, tracker.liveContexts - 1)
                      }
                      return originalLoseContext()
                    }
                  }
                  return Reflect.get(target, prop, receiver)
                },
              })
            }
            return ext
          }) as WebGLRenderingContext['getExtension']
        }
      }
      return ctx
    } as typeof HTMLCanvasElement.prototype.getContext
  })

  await page.goto('/')

  const shell = page.locator('.showcase-shell')
  await expect(shell).toHaveAttribute('data-scene-ready', 'true', { timeout: 15_000 })
  await expect(shell).toHaveAttribute('data-renderer-count', '1')

  // Single canvas and single active renderer instance
  await expect(page.locator('canvas')).toHaveCount(1)
  const canvasBox = await page.locator('canvas').boundingBox()
  expect(canvasBox).not.toBeNull()
  expect(canvasBox!.width).toBeGreaterThan(200)
  expect(canvasBox!.height).toBeGreaterThan(200)

  const trackerBeforeUnmount = await page.evaluate(() => {
    return (
      window as unknown as {
        __cognicoreWebGLTracker: { liveContexts: number; maxLiveContexts: number }
      }
    ).__cognicoreWebGLTracker
  })
  expect(trackerBeforeUnmount.maxLiveContexts).toBe(1)
  expect(trackerBeforeUnmount.liveContexts).toBe(1)

  // No horizontal overflow and controls fit inside viewport
  const layout = await page.evaluate(() => {
    const header = document.querySelector('.showcase-header')?.getBoundingClientRect()
    const panel = document.querySelector('.control-panel')?.getBoundingClientRect()
    return {
      overflowX: document.documentElement.scrollWidth - window.innerWidth,
      overflowY: document.documentElement.scrollHeight - window.innerHeight,
      viewportW: window.innerWidth,
      viewportH: window.innerHeight,
      headerRight: header ? header.right : 0,
      panelRight: panel ? panel.right : 0,
      panelBottom: panel ? panel.bottom : 0,
    }
  })
  expect(layout.overflowX).toBeLessThanOrEqual(1)
  expect(layout.overflowY).toBeLessThanOrEqual(1)
  expect(layout.headerRight).toBeLessThanOrEqual(layout.viewportW + 1)
  expect(layout.panelRight).toBeLessThanOrEqual(layout.viewportW + 1)
  expect(layout.panelBottom).toBeLessThanOrEqual(layout.viewportH + 1)

  if (process.env.CAPTURE_SCREENSHOT_DIR) {
    await page.waitForTimeout(300)
    await page.screenshot({
      path: `${process.env.CAPTURE_SCREENSHOT_DIR}/showcase-${testInfo.project.name}.png`,
    })
  }

  // Keyboard navigation across overlay controls
  const pauseBtn = page.getByRole('button', { name: /Pause motion|Resume motion/i })
  await pauseBtn.focus()
  await expect(pauseBtn).toBeFocused()
  const initialPressed = await pauseBtn.getAttribute('aria-pressed')
  await page.keyboard.press('Enter')
  await expect(pauseBtn).toHaveAttribute('aria-pressed', initialPressed === 'true' ? 'false' : 'true')

  await page.keyboard.press('Tab')
  const wireframeBtn = page.getByRole('button', { name: /Wireframe|Shaded view/i })
  await expect(wireframeBtn).toBeFocused()
  await page.keyboard.press('Space')
  await expect(wireframeBtn).toHaveAttribute('aria-pressed', 'true')

  await page.keyboard.press('Tab')
  const resetBtn = page.getByRole('button', { name: 'Reset view' })
  await expect(resetBtn).toBeFocused()
  await page.keyboard.press('Enter')

  // Unmount cleanup verification via keyboard activation of Hide 3D scene
  await page.keyboard.press('Tab')
  const hideBtn = page.getByRole('button', { name: 'Hide 3D scene' })
  await expect(hideBtn).toBeFocused()
  await page.keyboard.press('Enter')

  await expect(page.locator('canvas')).toHaveCount(0)
  await expect(shell).toHaveAttribute('data-renderer-count', '0')
  await expect(shell).toHaveAttribute('data-scene-mounted', 'false')
  await expect(page.getByText('3D scene unloaded')).toBeVisible()
  await expect
    .poll(
      async () =>
        page.evaluate(() => {
          return (
            window as unknown as {
              __cognicoreWebGLTracker: { liveContexts: number; maxLiveContexts: number }
            }
          ).__cognicoreWebGLTracker.liveContexts
        }),
      { timeout: 5_000 },
    )
    .toBe(0)

  // Remount verification
  const restoreBtn = page.locator('.fallback-card').getByRole('button', { name: 'Show 3D scene' })
  await restoreBtn.click()
  await expect(shell).toHaveAttribute('data-scene-ready', 'true', { timeout: 15_000 })
  await expect(shell).toHaveAttribute('data-renderer-count', '1')
  await expect(page.locator('canvas')).toHaveCount(1)

  expect(consoleErrors, `Unexpected console errors: ${consoleErrors.join('\n')}`).toEqual([])
  expect(pageErrors, `Unexpected page errors: ${pageErrors.join('\n')}`).toEqual([])
})

test('shows accessible fallback when WebGL is unavailable', async ({ page }) => {
  const { consoleErrors, pageErrors } = trackErrors(page)

  await page.addInitScript(() => {
    const originalGetContext = HTMLCanvasElement.prototype.getContext
    HTMLCanvasElement.prototype.getContext = function blockedWebGL(
      this: HTMLCanvasElement,
      contextId: string,
      options?: unknown,
    ) {
      if (contextId === 'webgl2' || contextId === 'webgl' || contextId === 'experimental-webgl') {
        return null
      }
      return originalGetContext.call(
        this,
        contextId as '2d',
        options as CanvasRenderingContext2DSettings,
      )
    } as typeof HTMLCanvasElement.prototype.getContext
  })

  await page.goto('/')

  const shell = page.locator('.showcase-shell')
  await expect(shell).toHaveAttribute('data-webgl-supported', 'false')
  await expect(page.getByRole('alert')).toContainText('WebGL is unavailable')
  await expect(page.locator('canvas')).toHaveCount(0)

  expect(consoleErrors, `Unexpected console errors: ${consoleErrors.join('\n')}`).toEqual([])
  expect(pageErrors, `Unexpected page errors: ${pageErrors.join('\n')}`).toEqual([])
})
