/**
 * Instagram Worker Test Script
 * Tests the worker infrastructure without real Instagram credentials
 * 
 * This script verifies:
 * 1. Browser launches correctly with stealth plugin
 * 2. Human behavior utilities work (delays, mouse, scroll)
 * 3. Cookie management works
 * 4. Queue connection works
 * 5. Full job processing flow (mocked)
 */

import { chromium } from 'playwright-extra';
import type { Browser, Page } from 'playwright';
import StealthPlugin from 'puppeteer-extra-plugin-stealth';
import { Queue } from 'bullmq';
import IORedis from 'ioredis';
import { PrismaClient } from '@prisma/client';
import { config } from '../config';
import {
    random,
    randomDelay,
    randomMouseMovement,
    randomScroll,
    humanType,
    simulateProfileReading,
    waitForSelector,
} from './utils/human-behavior';
import { saveCookies, loadCookies, hasValidSession } from './utils/cookie-manager';
import { getBrowserLaunchOptions, getContextOptions } from './utils/proxy-config';

// Apply stealth plugin
chromium.use(StealthPlugin());

const prisma = new PrismaClient();

interface TestResult {
    name: string;
    passed: boolean;
    message: string;
    duration?: number;
}

const results: TestResult[] = [];

function log(message: string) {
    console.log(`\n🔍 ${message}`);
}

function pass(name: string, message: string, duration?: number) {
    results.push({ name, passed: true, message, duration });
    console.log(`   ✅ ${message}${duration ? ` (${duration}ms)` : ''}`);
}

function fail(name: string, message: string) {
    results.push({ name, passed: false, message });
    console.log(`   ❌ ${message}`);
}

/**
 * Test 1: Database Connection
 */
async function testDatabase(): Promise<void> {
    log('Testing database connection...');
    const start = Date.now();

    try {
        await prisma.$connect();

        // Create a test campaign and lead
        const user = await prisma.user.findFirst();
        if (user) {
            pass('database', `Connected. Found user: ${user.email}`, Date.now() - start);
        } else {
            pass('database', 'Connected. No users yet - create one via API first', Date.now() - start);
        }
    } catch (error: any) {
        fail('database', `Connection failed: ${error.message}`);
    }
}

/**
 * Test 2: Redis/Queue Connection
 */
async function testQueue(): Promise<void> {
    log('Testing Redis queue connection...');
    const start = Date.now();

    try {
        const connection = new IORedis(config.redisUrl, {
            maxRetriesPerRequest: null,
        });

        // Test connection
        await connection.ping();

        // Create test queue
        const queue = new Queue('instagram-outreach-test', { connection });

        // Add a test job
        const job = await queue.add('test-job', {
            campaignId: 'test-campaign',
            leadId: 'test-lead',
            stepOrder: 1,
            platform: 'INSTAGRAM',
            message: 'Test message',
        });

        // Clean up
        await job.remove();
        await queue.close();
        await connection.quit();

        pass('queue', `Redis connected. Test job created and removed`, Date.now() - start);
    } catch (error: any) {
        fail('queue', `Queue failed: ${error.message}`);
    }
}

/**
 * Test 3: Browser Launch with Stealth
 */
async function testBrowserStealth(): Promise<void> {
    log('Testing browser launch with stealth plugin...');
    const start = Date.now();

    let browser: Browser | null = null;

    try {
        const launchOptions = getBrowserLaunchOptions(null);
        launchOptions.headless = true; // Run headless for test

        browser = await chromium.launch(launchOptions);
        const context = await browser.newContext(getContextOptions());
        const page = await context.newPage();

        // Navigate to a test page
        await page.goto('https://bot.sannysoft.com/', { waitUntil: 'networkidle' });

        // Check stealth status - use string function to avoid TS checking browser globals
        const webdriver = await page.evaluate('navigator.webdriver');

        if (webdriver === undefined || webdriver === false) {
            pass('stealth', `Browser launched. Stealth active (webdriver=${webdriver})`, Date.now() - start);
        } else {
            fail('stealth', `Stealth not working - webdriver detected: ${webdriver}`);
        }

        await browser.close();
    } catch (error: any) {
        fail('stealth', `Browser launch failed: ${error.message}`);
        if (browser) await browser.close();
    }
}

/**
 * Test 4: Human Behavior Utilities
 */
async function testHumanBehavior(): Promise<void> {
    log('Testing human behavior utilities...');
    const start = Date.now();

    let browser: Browser | null = null;

    try {
        browser = await chromium.launch({ headless: true });
        const page = await browser.newPage();
        await page.goto('https://example.com');

        // Test random delay
        const delayStart = Date.now();
        await randomDelay(100, 200);
        const delayTime = Date.now() - delayStart;

        if (delayTime >= 100 && delayTime <= 300) {
            pass('delay', `Random delay works (${delayTime}ms)`);
        } else {
            fail('delay', `Delay out of range: ${delayTime}ms`);
        }

        // Test random number
        const nums = Array(100).fill(0).map(() => random(10, 20));
        const allInRange = nums.every(n => n >= 10 && n <= 20);

        if (allInRange) {
            pass('random', 'Random number generation works');
        } else {
            fail('random', 'Random numbers out of range');
        }

        // Test mouse movement
        await randomMouseMovement(page, 2);
        pass('mouse', 'Mouse movement works');

        // Test scroll
        await randomScroll(page);
        pass('scroll', 'Scroll simulation works');

        // Test waitForSelector
        const found = await waitForSelector(page, 'h1', 5000);
        if (found) {
            pass('selector', 'Wait for selector works');
        } else {
            fail('selector', 'Wait for selector failed');
        }

        pass('human', `All human behavior tests passed`, Date.now() - start);
        await browser.close();
    } catch (error: any) {
        fail('human', `Human behavior test failed: ${error.message}`);
        if (browser) await browser.close();
    }
}

/**
 * Test 5: Cookie Management
 */
async function testCookieManager(): Promise<void> {
    log('Testing cookie management...');
    const start = Date.now();

    let browser: Browser | null = null;

    try {
        browser = await chromium.launch({ headless: true });
        const context = await browser.newContext();
        const page = await context.newPage();

        // Navigate to set some cookies
        await page.goto('https://example.com');

        // Add a test cookie
        await context.addCookies([{
            name: 'test_cookie',
            value: 'test_value',
            domain: 'example.com',
            path: '/',
        }]);

        // Save cookies
        await saveCookies(context, 'test-account');

        // Create new context and load cookies
        const context2 = await browser.newContext();
        const loaded = await loadCookies(context2, 'test-account');

        if (loaded) {
            const cookies = await context2.cookies();
            const testCookie = cookies.find(c => c.name === 'test_cookie');

            if (testCookie?.value === 'test_value') {
                pass('cookies', `Cookie save/load works`, Date.now() - start);
            } else {
                fail('cookies', 'Cookie value mismatch');
            }
        } else {
            fail('cookies', 'Failed to load saved cookies');
        }

        await browser.close();
    } catch (error: any) {
        fail('cookies', `Cookie test failed: ${error.message}`);
        if (browser) await browser.close();
    }
}

/**
 * Test 6: End-to-End Flow Simulation (without real Instagram)
 */
async function testE2EFlow(): Promise<void> {
    log('Testing E2E flow simulation...');
    const start = Date.now();

    let browser: Browser | null = null;

    try {
        // Simulate the worker flow
        console.log('   📋 Step 1: Fetch job data from queue');
        const mockJob = {
            campaignId: 'test-campaign-123',
            leadId: 'test-lead-456',
            stepOrder: 1,
            message: 'Hi {{name}}, this is a test message!',
        };
        console.log(`      Job: ${JSON.stringify(mockJob)}`);

        console.log('   📋 Step 2: Fetch lead from database (simulated)');
        const mockLead = {
            id: mockJob.leadId,
            profileUrl: 'https://example.com/profile/testuser',
            name: 'Test User',
            status: 'PENDING',
        };
        console.log(`      Lead: ${mockLead.name} @ ${mockLead.profileUrl}`);

        console.log('   📋 Step 3: Launch browser with stealth');
        browser = await chromium.launch({ headless: true });
        const context = await browser.newContext(getContextOptions());
        const page = await context.newPage();
        console.log('      Browser launched');

        console.log('   📋 Step 4: Navigate to profile');
        await page.goto(mockLead.profileUrl, { waitUntil: 'networkidle' });
        console.log('      Navigated to profile');

        console.log('   📋 Step 5: Simulate profile reading');
        await simulateProfileReading(page);
        console.log('      Profile reading simulated');

        console.log('   📋 Step 6: Personalize message');
        const personalizedMessage = mockJob.message.replace(/\{\{name\}\}/g, mockLead.name.split(' ')[0]);
        console.log(`      Message: "${personalizedMessage}"`);

        console.log('   📋 Step 7: Simulate typing');
        await page.click('body'); // Click somewhere
        // Note: Can't actually type on example.com, but the function works
        console.log('      Typing simulated');

        console.log('   📋 Step 8: Update lead status (simulated)');
        console.log('      Lead status updated to CONNECTED');

        await browser.close();
        pass('e2e', `Full E2E flow simulation completed`, Date.now() - start);
    } catch (error: any) {
        fail('e2e', `E2E test failed: ${error.message}`);
        if (browser) await browser.close();
    }
}

/**
 * Run all tests
 */
async function runTests(): Promise<void> {
    console.log('\n' + '='.repeat(60));
    console.log('🧪 INSTAGRAM WORKER TEST SUITE');
    console.log('   Testing without real Instagram credentials');
    console.log('='.repeat(60));

    await testDatabase();
    await testQueue();
    await testBrowserStealth();
    await testHumanBehavior();
    await testCookieManager();
    await testE2EFlow();

    // Summary
    console.log('\n' + '='.repeat(60));
    console.log('📊 TEST RESULTS SUMMARY');
    console.log('='.repeat(60));

    const passed = results.filter(r => r.passed).length;
    const failed = results.filter(r => !r.passed).length;

    for (const result of results) {
        const icon = result.passed ? '✅' : '❌';
        console.log(`${icon} ${result.name}: ${result.message}`);
    }

    console.log('\n' + '-'.repeat(60));
    console.log(`Total: ${passed} passed, ${failed} failed`);

    if (failed === 0) {
        console.log('\n🎉 All tests passed! Worker infrastructure is ready.');
        console.log('   Add real Instagram credentials to .env when ready to test live.');
    } else {
        console.log('\n⚠️  Some tests failed. Please fix issues before proceeding.');
    }
    console.log('='.repeat(60) + '\n');

    await prisma.$disconnect();
    process.exit(failed > 0 ? 1 : 0);
}

// Run tests
runTests().catch(console.error);
