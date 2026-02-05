/**
 * Cookie/Session Management for Instagram
 * Handles loading and saving session cookies to avoid repeated logins
 */

import { BrowserContext } from 'playwright';
import fs from 'fs/promises';
import path from 'path';

const COOKIES_DIR = path.join(process.cwd(), '.cookies');

/**
 * Ensure cookies directory exists
 */
async function ensureCookiesDir(): Promise<void> {
    try {
        await fs.mkdir(COOKIES_DIR, { recursive: true });
    } catch (error) {
        // Directory exists
    }
}

/**
 * Get cookie file path for a specific account
 */
function getCookiePath(accountId: string): string {
    return path.join(COOKIES_DIR, `instagram_${accountId}.json`);
}

/**
 * Save cookies from browser context to file
 */
export async function saveCookies(
    context: BrowserContext,
    accountId: string
): Promise<void> {
    await ensureCookiesDir();

    const cookies = await context.cookies();
    const cookiePath = getCookiePath(accountId);

    await fs.writeFile(cookiePath, JSON.stringify(cookies, null, 2));
    console.log(`🍪 Cookies saved for account: ${accountId}`);
}

/**
 * Load cookies from file into browser context
 * Returns true if cookies were loaded successfully
 */
export async function loadCookies(
    context: BrowserContext,
    accountId: string
): Promise<boolean> {
    const cookiePath = getCookiePath(accountId);

    try {
        const cookieData = await fs.readFile(cookiePath, 'utf-8');
        const cookies = JSON.parse(cookieData);

        if (cookies && cookies.length > 0) {
            await context.addCookies(cookies);
            console.log(`🍪 Cookies loaded for account: ${accountId}`);
            return true;
        }
    } catch (error) {
        // No cookies file exists or it's invalid
        console.log(`🍪 No existing cookies for account: ${accountId}`);
    }

    return false;
}

/**
 * Clear cookies for an account
 */
export async function clearCookies(accountId: string): Promise<void> {
    const cookiePath = getCookiePath(accountId);

    try {
        await fs.unlink(cookiePath);
        console.log(`🗑️ Cookies cleared for account: ${accountId}`);
    } catch (error) {
        // File doesn't exist
    }
}

/**
 * Check if valid session exists by checking for session cookies
 */
export async function hasValidSession(accountId: string): Promise<boolean> {
    const cookiePath = getCookiePath(accountId);

    try {
        const stat = await fs.stat(cookiePath);

        // Check if cookies are less than 24 hours old
        const maxAge = 24 * 60 * 60 * 1000; // 24 hours
        const isRecent = Date.now() - stat.mtimeMs < maxAge;

        if (!isRecent) {
            console.log(`🍪 Cookies expired for account: ${accountId}`);
            return false;
        }

        return true;
    } catch (error) {
        return false;
    }
}
