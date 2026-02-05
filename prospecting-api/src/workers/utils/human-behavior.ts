/**
 * Human Behavior Simulation Utilities
 * Helps avoid bot detection by simulating natural human interactions
 */

import { Page } from 'playwright';

/**
 * Generate random number between min and max
 */
export function random(min: number, max: number): number {
    return Math.floor(Math.random() * (max - min + 1)) + min;
}

/**
 * Wait for a random amount of time
 */
export async function randomDelay(min: number = 1000, max: number = 3000): Promise<void> {
    const delay = random(min, max);
    await new Promise((resolve) => setTimeout(resolve, delay));
}

/**
 * Move mouse to random positions on the page
 */
export async function randomMouseMovement(page: Page, movements: number = 3): Promise<void> {
    const viewport = page.viewportSize();
    if (!viewport) return;

    for (let i = 0; i < movements; i++) {
        const x = random(100, viewport.width - 100);
        const y = random(100, viewport.height - 100);

        await page.mouse.move(x, y, {
            steps: random(10, 25), // Smooth movement
        });

        await randomDelay(200, 500);
    }
}

/**
 * Perform a random scroll on the page
 */
export async function randomScroll(page: Page): Promise<void> {
    const scrollAmount = random(100, 400);
    const direction = Math.random() > 0.3 ? 1 : -1; // 70% scroll down

    await page.mouse.wheel(0, scrollAmount * direction);
    await randomDelay(500, 1500);
}

/**
 * Type text with human-like delays between keystrokes
 */
export async function humanType(page: Page, selector: string, text: string): Promise<void> {
    await page.click(selector);
    await randomDelay(200, 500);

    for (const char of text) {
        await page.keyboard.type(char, { delay: random(50, 150) });

        // Occasionally pause like a human thinking
        if (Math.random() < 0.1) {
            await randomDelay(200, 800);
        }
    }
}

/**
 * Simulate reading a profile (scroll, pause, look around)
 */
export async function simulateProfileReading(page: Page): Promise<void> {
    // Initial pause to "load" the page
    await randomDelay(2000, 4000);

    // Random scrolls
    const scrollCount = random(2, 5);
    for (let i = 0; i < scrollCount; i++) {
        await randomScroll(page);
        await randomDelay(1000, 3000);
    }

    // Mouse movements
    await randomMouseMovement(page, random(2, 4));

    // Final reading time
    await randomDelay(2000, 5000);
}

/**
 * Wait for element with retry
 */
export async function waitForSelector(
    page: Page,
    selector: string,
    timeout: number = 10000
): Promise<boolean> {
    try {
        await page.waitForSelector(selector, { timeout });
        return true;
    } catch {
        return false;
    }
}

/**
 * Safe click with human behavior
 */
export async function safeClick(page: Page, selector: string): Promise<boolean> {
    try {
        // Hover first
        await page.hover(selector);
        await randomDelay(200, 500);

        // Then click
        await page.click(selector);
        return true;
    } catch (error) {
        console.error(`Failed to click ${selector}:`, error);
        return false;
    }
}
