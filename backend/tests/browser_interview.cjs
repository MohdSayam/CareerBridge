const { chromium } = require('playwright')
const { origin, tokens } = JSON.parse(require('node:fs').readFileSync(0, 'utf8'))

async function participant(browser, role, token) {
  const page = await browser.newPage()
  page.setDefaultTimeout(15000)
  await page.route('**/*', route => new URL(route.request().url()).origin === origin
    ? route.continue() : route.abort())
  // Google sign-in is deliberately offline. The fixture signs in both users.
  await page.addInitScript(({ role, token, origin }) => {
    if (location.origin !== origin) return
    localStorage.setItem('role', role)
    localStorage.setItem('access_token', token)
    localStorage.setItem('profile_complete', 'true')
    // Observe the app's actual peer connection without changing negotiation.
    window.RTCPeerConnection = class extends RTCPeerConnection {
      constructor(options) {
        super(options)
        window.testPeer = this
      }
    }
  }, { role, token, origin })
  await page.goto(origin + '/interview/1')
  return page
}

async function checkMedia(page) {
  await page.getByText('Live', { exact: true }).waitFor()
  await page.waitForFunction(async () => {
    const stats = await window.testPeer.getStats()
    const inbound = [...stats.values()].filter(r => r.type === 'inbound-rtp')
    return inbound.some(r => r.kind === 'video' && r.framesDecoded > 4) &&
      inbound.some(r => r.kind === 'audio' && r.bytesReceived > 0)
  })
}

async function run() {
  const browser = await chromium.launch({ args: [
    '--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream',
    '--autoplay-policy=no-user-gesture-required'
  ] })
  try {
    const student = await participant(browser, 'student', tokens[0])
    const company = await participant(browser, 'company', tokens[1])
    const both = () => Promise.all([student, company].map(checkMedia))
    await both()
    console.log('Both browsers receive audio and decode video')
    await student.getByTitle('Mute', { exact: true }).click()
    await student.getByTitle('Unmute', { exact: true }).click()
    await student.getByTitle('Turn off camera').click()
    await student.getByTitle('Turn on camera').click()
    await company.getByTitle('Share screen').click()
    await company.getByTitle('Stop sharing').click()
    await company.getByTitle('Share screen').waitFor()
    await both()
    console.log('Mute, camera and screen-share controls passed')
    await company.reload()
    await both()
    console.log('Audio and video resumed after reload')
    await student.getByText('End Call', { exact: true }).first().click()
    await student.waitForFunction(() => window.testPeer.connectionState === 'closed')
    await company.waitForFunction(() => window.testPeer.connectionState === 'closed')
    console.log('Call ended')
  } finally {
    await browser.close()
  }
}
run().catch(error => { console.error(error); process.exitCode = 1 })
