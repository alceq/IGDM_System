/**
 * Proxy Configuration for Browser Automation
 * Manages residential proxy setup for avoiding IP bans
 */

export interface ProxyConfig {
    server: string;
    username?: string;
    password?: string;
}

/**
 * Parse proxy URL from environment or database
 * Supports formats:
 * - http://user:pass@host:port
 * - host:port:user:pass
 * - host:port
 */
export function parseProxyUrl(proxyUrl: string): ProxyConfig | null {
    if (!proxyUrl) return null;

    try {
        // Try URL format first
        if (proxyUrl.startsWith('http')) {
            const url = new URL(proxyUrl);
            return {
                server: `${url.protocol}//${url.hostname}:${url.port}`,
                username: url.username || undefined,
                password: url.password || undefined,
            };
        }

        // Try host:port:user:pass format
        const parts = proxyUrl.split(':');

        if (parts.length === 4) {
            return {
                server: `http://${parts[0]}:${parts[1]}`,
                username: parts[2],
                password: parts[3],
            };
        }

        if (parts.length === 2) {
            return {
                server: `http://${parts[0]}:${parts[1]}`,
            };
        }

        console.error('Invalid proxy format:', proxyUrl);
        return null;
    } catch (error) {
        console.error('Failed to parse proxy URL:', error);
        return null;
    }
}

/**
 * Get proxy config from environment
 */
export function getProxyFromEnv(): ProxyConfig | null {
    const proxyUrl = process.env.INSTAGRAM_PROXY;

    if (!proxyUrl) {
        console.log('ℹ️ No proxy configured (INSTAGRAM_PROXY)');
        return null;
    }

    return parseProxyUrl(proxyUrl);
}

/**
 * Build Playwright browser launch options with proxy
 */
export function getBrowserLaunchOptions(proxy?: ProxyConfig | null) {
    const options: any = {
        headless: false, // Debug mode - set to true in production
        slowMo: 50, // Slow down actions slightly
        args: [
            '--disable-blink-features=AutomationControlled',
            '--no-sandbox',
            '--disable-setuid-sandbox',
            '--disable-dev-shm-usage',
        ],
    };

    if (proxy) {
        options.proxy = {
            server: proxy.server,
            username: proxy.username,
            password: proxy.password,
        };
        console.log(`🌐 Using proxy: ${proxy.server}`);
    }

    return options;
}

/**
 * Build browser context options with realistic settings
 */
export function getContextOptions() {
    return {
        viewport: { width: 1280, height: 720 },
        userAgent:
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        locale: 'en-US',
        timezoneId: 'America/New_York',
        geolocation: { longitude: -73.935242, latitude: 40.730610 }, // NYC
        permissions: ['geolocation'],
        colorScheme: 'light' as const,
        deviceScaleFactor: 2,
    };
}
