/**
 * Instagram Bot Worker
 * Processes outreach jobs from the instagram-outreach BullMQ queue
 * Uses Playwright with stealth plugin for automation
 */

import { Worker, Job } from 'bullmq';
import IORedis from 'ioredis';
import { chromium } from 'playwright-extra';
import type { Browser, BrowserContext, Page } from 'playwright';
import StealthPlugin from 'puppeteer-extra-plugin-stealth';
import { PrismaClient, LeadStatus } from '@prisma/client';
import { config } from '../config';
import { OutreachJobData } from '../models/types';

// Utilities
import {
    random,
    randomDelay,
    randomMouseMovement,
    simulateProfileReading,
    humanType,
    safeClick,
    waitForSelector,
} from './utils/human-behavior';
import { saveCookies, loadCookies, clearCookies } from './utils/cookie-manager';
import {
    getProxyFromEnv,
    getBrowserLaunchOptions,
    getContextOptions,
} from './utils/proxy-config';

// Apply stealth plugin
chromium.use(StealthPlugin());

const prisma = new PrismaClient();

// Instagram selectors (may need updates if Instagram changes UI)
const SELECTORS = {
    // Login
    usernameInput: 'input[name="username"]',
    passwordInput: 'input[name="password"]',
    loginButton: 'button[type="submit"]',
    notNowButton: 'button:has-text("Not Now")',
    saveLoginButton: 'button:has-text("Save Info")',

    // Profile
    messageButton: 'div[role="button"]:has-text("Message")',
    messageButtonAlt: 'a[href*="/direct/t/"]',

    // DM Dialog
    messageTextarea: 'div[role="textbox"]',
    sendButton: 'button[type="submit"]:has-text("Send")',
    sendButtonAlt: 'div[role="button"]:has-text("Send")',

    // Verification
    loggedInIndicator: 'svg[aria-label="Home"]',
    profileNotFound: 'text="Sorry, this page isn\'t available"',
};

interface WorkerOptions {
    accountId?: string;
    concurrency?: number;
}

/**
 * Instagram Worker Class
 * Handles job processing with browser automation
 */
export class InstagramWorker {
    private worker: Worker<OutreachJobData>;
    private browser: Browser | null = null;
    private context: BrowserContext | null = null;
    private page: Page | null = null;
    private accountId: string;
    private isLoggedIn: boolean = false;

    constructor(options: WorkerOptions = {}) {
        this.accountId = options.accountId || 'default';

        const connection = new IORedis(config.redisUrl, {
            maxRetriesPerRequest: null,
        });

        this.worker = new Worker<OutreachJobData>(
            'instagram-outreach',
            async (job) => this.processJob(job),
            {
                connection,
                concurrency: options.concurrency || 1,
                limiter: {
                    max: 10, // Max 10 jobs
                    duration: 60000, // Per minute (rate limiting)
                },
            }
        );

        this.setupEventHandlers();
        console.log('📱 Instagram Worker initialized');
    }

    /**
     * Setup worker event handlers
     */
    private setupEventHandlers(): void {
        this.worker.on('completed', (job) => {
            console.log(`✅ Job ${job.id} completed successfully`);
        });

        this.worker.on('failed', (job, err) => {
            console.error(`❌ Job ${job?.id} failed:`, err.message);
        });

        this.worker.on('error', (err) => {
            console.error('Worker error:', err);
        });
    }

    /**
     * Main job processor
     */
    private async processJob(job: Job<OutreachJobData>): Promise<void> {
        const { campaignId, leadId, stepOrder, message } = job.data;
        console.log(`\n📨 Processing job: lead=${leadId}, step=${stepOrder}`);

        try {
            // 1. Fetch lead and campaign from database
            const lead = await prisma.lead.findUnique({
                where: { id: leadId },
                include: { campaign: true },
            });

            if (!lead) {
                throw new Error(`Lead not found: ${leadId}`);
            }

            if (lead.status !== LeadStatus.PENDING) {
                console.log(`⏭️ Skipping lead ${leadId}: status is ${lead.status}`);
                return;
            }

            // 2. Ensure browser is launched
            await this.ensureBrowser();

            // 3. Navigate to profile and send DM
            const success = await this.sendDirectMessage(lead.profileUrl, message, lead.name);

            // 4. Update lead status
            if (success) {
                await prisma.lead.update({
                    where: { id: leadId },
                    data: { status: LeadStatus.CONNECTED },
                });
                console.log(`✅ Lead ${leadId} marked as CONNECTED`);
            } else {
                await prisma.lead.update({
                    where: { id: leadId },
                    data: { status: LeadStatus.FAILED },
                });
                console.log(`❌ Lead ${leadId} marked as FAILED`);
            }
        } catch (error: any) {
            console.error(`Error processing job ${job.id}:`, error.message);

            // Update lead as failed
            await prisma.lead.update({
                where: { id: leadId },
                data: { status: LeadStatus.FAILED },
            });

            // Check for account ban indicators
            if (this.isBanIndicator(error.message)) {
                console.error('🚨 POSSIBLE ACCOUNT BAN DETECTED - Stopping worker');
                await this.close();
                throw new Error('Account possibly banned');
            }

            throw error;
        }
    }

    /**
     * Ensure browser is launched and logged in
     */
    private async ensureBrowser(): Promise<void> {
        if (this.browser && this.isLoggedIn) {
            return;
        }

        // Launch browser with stealth and proxy
        const proxy = getProxyFromEnv();
        const launchOptions = getBrowserLaunchOptions(proxy);

        console.log('🚀 Launching browser...');
        this.browser = await chromium.launch(launchOptions);

        // Create context with realistic settings
        const contextOptions = getContextOptions();
        this.context = await this.browser.newContext(contextOptions);

        // Try to load existing cookies
        const hasCookies = await loadCookies(this.context, this.accountId);

        this.page = await this.context.newPage();

        // Navigate to Instagram
        await this.page.goto('https://www.instagram.com/', { waitUntil: 'networkidle' });
        await randomDelay(2000, 4000);

        // Check if already logged in
        const isLoggedIn = await waitForSelector(this.page, SELECTORS.loggedInIndicator, 5000);

        if (isLoggedIn) {
            console.log('✅ Already logged in via cookies');
            this.isLoggedIn = true;
            return;
        }

        // Need to login
        console.log('🔐 Logging in...');
        await this.login();
    }

    /**
     * Login to Instagram
     */
    private async login(): Promise<void> {
        if (!this.page) throw new Error('Page not initialized');

        const username = process.env.INSTAGRAM_USERNAME;
        const password = process.env.INSTAGRAM_PASSWORD;

        if (!username || !password) {
            throw new Error('INSTAGRAM_USERNAME and INSTAGRAM_PASSWORD env vars required');
        }

        // Navigate to login page
        await this.page.goto('https://www.instagram.com/accounts/login/', {
            waitUntil: 'networkidle',
        });
        await randomDelay(2000, 4000);

        // Handle cookie consent popup if present
        try {
            await this.page.click('button:has-text("Allow all cookies")', { timeout: 3000 });
            await randomDelay(1000, 2000);
        } catch {
            // No cookie popup
        }

        // Enter credentials with human-like typing
        await humanType(this.page, SELECTORS.usernameInput, username);
        await randomDelay(500, 1000);
        await humanType(this.page, SELECTORS.passwordInput, password);
        await randomDelay(500, 1500);

        // Click login
        await safeClick(this.page, SELECTORS.loginButton);
        await randomDelay(3000, 5000);

        // Wait for navigation
        await this.page.waitForLoadState('networkidle');

        // Handle "Save Login Info" prompt
        try {
            await this.page.click(SELECTORS.saveLoginButton, { timeout: 5000 });
            await randomDelay(1000, 2000);
        } catch {
            // Prompt not shown
        }

        // Handle "Turn on Notifications" prompt
        try {
            await this.page.click(SELECTORS.notNowButton, { timeout: 5000 });
            await randomDelay(1000, 2000);
        } catch {
            // Prompt not shown
        }

        // Verify login success
        const loggedIn = await waitForSelector(this.page, SELECTORS.loggedInIndicator, 10000);

        if (!loggedIn) {
            // Check for challenge/2FA
            const pageContent = await this.page.content();
            if (pageContent.includes('challenge') || pageContent.includes('verification')) {
                throw new Error('Login challenge detected - manual intervention required');
            }
            throw new Error('Login failed - could not verify login');
        }

        // Save cookies for future sessions
        if (this.context) {
            await saveCookies(this.context, this.accountId);
        }

        this.isLoggedIn = true;
        console.log('✅ Login successful');
    }

    /**
     * Send a direct message to a profile
     */
    private async sendDirectMessage(
        profileUrl: string,
        messageTemplate: string,
        leadName: string
    ): Promise<boolean> {
        if (!this.page) throw new Error('Page not initialized');

        try {
            // Personalize message
            const message = messageTemplate.replace(/\{\{name\}\}/g, leadName.split(' ')[0]);

            console.log(`📍 Navigating to profile: ${profileUrl}`);
            await this.page.goto(profileUrl, { waitUntil: 'networkidle' });
            await randomDelay(2000, 4000);

            // Check if profile exists
            const notFound = await waitForSelector(this.page, SELECTORS.profileNotFound, 2000);
            if (notFound) {
                console.log('❌ Profile not found');
                return false;
            }

            // Simulate reading the profile
            await simulateProfileReading(this.page);

            // Find and click message button
            let messageClicked = await safeClick(this.page, SELECTORS.messageButton);
            if (!messageClicked) {
                messageClicked = await safeClick(this.page, SELECTORS.messageButtonAlt);
            }

            if (!messageClicked) {
                console.log('❌ Could not find message button');
                return false;
            }

            await randomDelay(2000, 4000);

            // Wait for DM dialog to open
            const textareaVisible = await waitForSelector(
                this.page,
                SELECTORS.messageTextarea,
                10000
            );

            if (!textareaVisible) {
                console.log('❌ DM dialog did not open');
                return false;
            }

            // Random pause before typing (simulate thinking)
            await randomDelay(1500, 3500);

            // Type the message with human-like timing
            await humanType(this.page, SELECTORS.messageTextarea, message);

            // Pause before sending
            await randomDelay(1000, 2500);

            // Send the message
            let sent = await safeClick(this.page, SELECTORS.sendButton);
            if (!sent) {
                sent = await safeClick(this.page, SELECTORS.sendButtonAlt);
            }

            if (!sent) {
                // Try pressing Enter as fallback
                await this.page.keyboard.press('Enter');
            }

            await randomDelay(2000, 4000);

            console.log(`✅ Message sent to ${leadName}`);
            return true;
        } catch (error: any) {
            console.error(`Error sending DM: ${error.message}`);
            return false;
        }
    }

    /**
     * Check if error indicates account ban
     */
    private isBanIndicator(errorMessage: string): boolean {
        const banIndicators = [
            'temporarily blocked',
            'action blocked',
            'try again later',
            'suspicious activity',
            'account has been disabled',
            'verify your identity',
        ];

        const lowerMessage = errorMessage.toLowerCase();
        return banIndicators.some((indicator) => lowerMessage.includes(indicator));
    }

    /**
     * Close browser and cleanup
     */
    async close(): Promise<void> {
        if (this.browser) {
            // Save cookies before closing
            if (this.context) {
                await saveCookies(this.context, this.accountId);
            }
            await this.browser.close();
            this.browser = null;
            this.context = null;
            this.page = null;
            this.isLoggedIn = false;
        }

        await this.worker.close();
        console.log('📱 Instagram Worker closed');
    }
}

/**
 * Start the Instagram worker
 */
export async function startInstagramWorker(): Promise<InstagramWorker> {
    const worker = new InstagramWorker({
        accountId: process.env.INSTAGRAM_ACCOUNT_ID || 'default',
        concurrency: 1, // One job at a time for safety
    });

    console.log('🚀 Instagram Worker started');
    return worker;
}

// Run if executed directly
if (require.main === module) {
    startInstagramWorker().catch(console.error);
}
