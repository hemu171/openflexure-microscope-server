import { defineUnlighthouseConfig } from 'unlighthouse/config'

const interceptedPages = new WeakSet()

export default defineUnlighthouseConfig({
  // Webapp's Base URL
  site: 'http://localhost:5000',

  // Explicitly listing URLs disables sitemap, robots.txt, and crawling
  urls: [
    '/#/view',
    '/#/control',
    '/#/slide-scan',
    '/#/gallery',
    '/#/settings/display',
    '/#/settings/stage-control',
    '/#/settings/camera',
    '/#/settings/stage',
    '/#/settings/mapping',
    '/#/settings/tour',
    '/#/logging',
    '/#/about',
    '/#/power',
    // Add any known /:serverTab routes here if needed, e.g.:
    '/#/timelapse',
  ],

  scanner: {
    // Required for client-rendered Vue SPAs
    skipJavascript: false,
    // Optional: set to 'desktop' if this is primarily a lab/desktop UI
    device: 'desktop',
  },

  lighthouseOptions: {
    onlyCategories: ['performance', 'accessibility', 'best-practices'],
    maxWaitForLoad: 45000,
  },

  puppeteerOptions: {
    args: [
      '--no-sandbox',
      '--disable-setuid-sandbox',
      '--disable-dev-shm-usage',
    ],
  },

  chrome: {
    useSystem: true,
  },

  ci: {
    // Optional: fail CI if scores drop below thresholds
    budget: {
      performance: 80,
      accessibility: 90,
      'best-practices': 90,
    },
    buildStatic: true,
    reporter: 'jsonSimple',
  },
  hooks: {
    'puppeteer:before-goto': async (page) => {
      // Avoid attaching duplicate listeners if Unlighthouse reuses a tab
      if (interceptedPages.has(page)) return
      interceptedPages.add(page)

      await page.setRequestInterception(true)

      page.on('request', (request) => {
        if (request.isInterceptResolutionHandled()) return

        const url = request.url()

        // Prevent CalibrationWizard and auto-tour from opening
        if (
          url.endsWith('/calibration_required') ||
          url.endsWith('/system/tour_required')
        ) {
          request.respond({
            status: 200,
            contentType: 'application/json',
            body: 'false',
          })
          return
        }

        request.continue()
      })
    },
  },
})
