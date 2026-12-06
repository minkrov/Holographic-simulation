import assert from 'node:assert/strict';
import { mkdir } from 'node:fs/promises';
import path from 'node:path';
import { chromium } from 'playwright';

const site = process.argv[2];
assert.ok(site, 'Usage: node scripts/relive/check-player.mjs https://<app site>/');
const watch = new URL('watch/', `${site.replace(/\/$/, '')}/`).href;
const executablePath = process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE;
const browser = await chromium.launch({
  executablePath,
  ...(executablePath && {
    args: ['--no-zygote', '--single-process', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
  }),
});
const captures = process.env.FILM_QA_DIR;
const errors = [];
try {
  const page = await browser.newPage({ viewport: { width: 1440, height: 920 } });
  page.setDefaultTimeout(15000);
  page.on('pageerror', (error) => errors.push(error.message));
  page.on('response', (response) => {
    if (response.status() >= 400 && response.url().startsWith(watch)) {
      errors.push(`${response.status()} ${response.url()}`);
    }
  });
  const response = await page.goto(watch);
  assert.equal(response?.status(), 200);
  const video = page.locator('video');
  await page.waitForFunction(() => document.querySelector('video')?.readyState >= 1);
  const { duration, videoWidth, videoHeight, paused } = await video.evaluate((v) => ({
    duration: v.duration, videoWidth: v.videoWidth, videoHeight: v.videoHeight, paused: v.paused,
  }));
  assert.ok(paused, 'No autoplay');
  assert.ok(Math.abs(duration - 79.6) < .2, `Unexpected duration: ${duration}`);
  assert.deepEqual([videoWidth, videoHeight], [1920, 1080]);
  assert.equal(await page.getByRole('link', { name: /Download MP4/ }).getAttribute('href'), './orion-workbench-demo.mp4');
  assert.equal(await page.getByRole('link', { name: /Open workbench/ }).getAttribute('href'), '../');
  if (captures) {
    await mkdir(captures, { recursive: true });
    await page.screenshot({ path: path.join(captures, 'watch-desktop.png') });
  }

  await page.getByRole('button', { name: 'Play demo' }).click();
  await page.waitForFunction(() => {
    const v = document.querySelector('video');
    return !v.paused && v.currentTime > .4 && v.getVideoPlaybackQuality().totalVideoFrames > 8;
  });
  const compare = page.getByRole('link', { name: /Compare revisions/ });
  await compare.click();
  await page.waitForFunction(() => {
    const v = document.querySelector('video');
    return !v.seeking && !v.paused && v.currentTime >= 37.52 && v.currentTime < 41.52;
  });
  assert.equal(await compare.getAttribute('aria-current'), 'true');
  await page.getByRole('link', { name: /Try it yourself/ }).click();
  await page.waitForFunction(() => {
    const v = document.querySelector('video');
    return !v.seeking && !v.error && v.currentTime >= 72.1;
  });

  await page.setViewportSize({ width: 390, height: 844 });
  await page.reload();
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), 'Phone layout overflows');
  if (captures) await page.screenshot({ path: path.join(captures, 'watch-phone.png'), fullPage: true });
  await page.locator('summary').click();
  assert.ok(await page.getByText(/42 millimetres before, 44 after/).isVisible());
  assert.deepEqual(errors, []);
  console.log(`Anonymous 1080p playback, chapter seeking and mobile transcript verified: ${watch}`);
} finally {
  await browser.close();
}
