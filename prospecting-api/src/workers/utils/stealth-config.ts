/**
 * Stealth Configuration Utilities
 * Advanced fingerprint randomization and anti-detection measures
 */

import type { LaunchOptions, BrowserContextOptions } from 'playwright';

// User agent strings - modern browsers
const USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
];

// Screen resolutions
const RESOLUTIONS = [
    { width: 1920, height: 1080 },
    { width: 1680, height: 1050 },
    { width: 1440, height: 900 },
    { width: 1536, height: 864 },
    { width: 2560, height: 1440 },
];

// Timezones (US-based for US market)
const TIMEZONES = [
    'America/New_York',
    'America/Chicago',
    'America/Denver',
    'America/Los_Angeles',
    'America/Phoenix',
];

// Locales
const LOCALES = ['en-US', 'en-GB', 'en-CA'];

// WebGL vendors/renderers for fingerprint
const WEBGL_CONFIGS = [
    { vendor: 'Google Inc. (NVIDIA)', renderer: 'ANGLE (NVIDIA, NVIDIA GeForce GTX 1080 Direct3D11 vs_5_0 ps_5_0, D3D11)' },
    { vendor: 'Google Inc. (AMD)', renderer: 'ANGLE (AMD, AMD Radeon RX 580 Series Direct3D11 vs_5_0 ps_5_0, D3D11)' },
    { vendor: 'Apple Inc.', renderer: 'Apple M1 Pro' },
    { vendor: 'Intel Inc.', renderer: 'Intel Iris Plus Graphics OpenGL Engine' },
];

/**
 * Get random element from array
 */
function random<T>(arr: T[]): T {
    return arr[Math.floor(Math.random() * arr.length)];
}

/**
 * Generate random fingerprint configuration
 */
export function generateFingerprint() {
    const resolution = random(RESOLUTIONS);
    const webgl = random(WEBGL_CONFIGS);

    return {
        userAgent: random(USER_AGENTS),
        viewport: resolution,
        screen: {
            width: resolution.width,
            height: resolution.height,
        },
        timezone: random(TIMEZONES),
        locale: random(LOCALES),
        webgl,
        colorDepth: random([24, 32]),
        deviceMemory: random([4, 8, 16, 32]),
        hardwareConcurrency: random([4, 6, 8, 12, 16]),
    };
}

/**
 * Get stealth browser launch options
 */
export function getStealthLaunchOptions(proxy?: {
    server: string;
    username: string;
    password: string;
} | null): LaunchOptions {
    const options: LaunchOptions = {
        headless: process.env.HEADLESS_MODE !== 'false',
        slowMo: parseInt(process.env.BROWSER_SLOWMO || '50'),
        args: [
            '--no-sandbox',
            '--disable-setuid-sandbox',
            '--disable-blink-features=AutomationControlled',
            '--disable-features=IsolateOrigins,site-per-process',
            '--disable-web-security',
            '--disable-features=BlockInsecurePrivateNetworkRequests',
            // Prevent WebRTC IP leak
            '--disable-webrtc-encryption',
            '--disable-webrtc-hw-encoding',
            '--disable-webrtc-hw-decoding',
            '--force-webrtc-ip-handling-policy=disable_non_proxied_udp',
            // Memory optimization
            '--disable-dev-shm-usage',
            '--disable-gpu',
            // Disable automation flags
            '--disable-automation',
            '--disable-infobars',
        ],
        ignoreDefaultArgs: ['--enable-automation'],
    };

    if (proxy) {
        options.proxy = {
            server: proxy.server,
            username: proxy.username,
            password: proxy.password,
        };
    }

    return options;
}

/**
 * Get stealth context options with randomized fingerprint
 */
export function getStealthContextOptions(): BrowserContextOptions {
    const fingerprint = generateFingerprint();
    const shouldRandomize = process.env.RANDOMIZE_FINGERPRINT === 'true';

    return {
        userAgent: shouldRandomize ? fingerprint.userAgent : USER_AGENTS[0],
        viewport: shouldRandomize ? fingerprint.viewport : RESOLUTIONS[0],
        screen: shouldRandomize ? fingerprint.screen : undefined,
        locale: shouldRandomize ? fingerprint.locale : 'en-US',
        timezoneId: shouldRandomize ? fingerprint.timezone : 'America/New_York',
        geolocation: undefined, // Disabled for privacy
        permissions: [], // Request no permissions
        colorScheme: 'dark',
        deviceScaleFactor: random([1, 1.25, 1.5, 2]),
        hasTouch: false,
        isMobile: false,
        javaScriptEnabled: true,
        bypassCSP: false,
        ignoreHTTPSErrors: true,
        // Extra HTTP headers to appear more legitimate
        extraHTTPHeaders: {
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
            'sec-ch-ua': '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
            'sec-ch-ua-mobile': '?0',
            'sec-ch-ua-platform': '"Windows"',
        },
    };
}

/**
 * Inject anti-detection scripts into page
 */
export async function injectStealthScripts(page: any): Promise<void> {
    // Use string-based script to avoid TypeScript errors with browser globals
    await page.addInitScript(`
    // Override navigator.webdriver
    Object.defineProperty(navigator, 'webdriver', {
      get: () => undefined,
    });
    
    // Override plugins
    Object.defineProperty(navigator, 'plugins', {
      get: () => [1, 2, 3, 4, 5],
    });
    
    // Override languages
    Object.defineProperty(navigator, 'languages', {
      get: () => ['en-US', 'en'],
    });
    
    // Override permissions
    const originalQuery = navigator.permissions.query;
    navigator.permissions.query = (parameters) =>
      parameters.name === 'notifications'
        ? Promise.resolve({ state: 'denied', onchange: null })
        : originalQuery(parameters);
    
    // Mask chrome automation
    window.chrome = {
      runtime: {},
    };
    
    // Override connection type
    Object.defineProperty(navigator, 'connection', {
      get: () => ({
        effectiveType: '4g',
        rtt: 100,
        downlink: 10,
        saveData: false,
      }),
    });
  `);
}

/**
 * Clear all traces from browser context
 */
export async function clearTraces(context: any): Promise<void> {
    try {
        // Clear cookies
        await context.clearCookies();

        // Clear storage for all origins
        const pages = context.pages();
        for (const page of pages) {
            await page.evaluate(`
        try {
          localStorage.clear();
          sessionStorage.clear();
          
          // Clear IndexedDB
          if (indexedDB.databases) {
            indexedDB.databases().then((dbs) => {
              dbs.forEach((db) => indexedDB.deleteDatabase(db.name));
            });
          }
        } catch (e) {
          // Ignore errors
        }
      `);
        }

        console.log('🧹 Browser traces cleared');
    } catch (error) {
        console.warn('⚠️  Error clearing traces:', error);
    }
}
