import { Queue, Job } from 'bullmq';
import IORedis from 'ioredis';
import { config } from '../config';
import { OutreachJobData } from '../models/types';

/**
 * Queue Service
 * Manages BullMQ queues for LinkedIn and Instagram outreach
 */
export class QueueService {
    private connection: IORedis;
    private linkedinQueue: Queue<OutreachJobData>;
    private instagramQueue: Queue<OutreachJobData>;

    constructor() {
        // Redis connection
        this.connection = new IORedis(config.redisUrl, {
            maxRetriesPerRequest: null,
        });

        // Create separate queues for each platform
        this.linkedinQueue = new Queue<OutreachJobData>('linkedin-outreach', {
            connection: this.connection,
            defaultJobOptions: {
                attempts: 3,
                backoff: {
                    type: 'exponential',
                    delay: 60000, // 1 minute
                },
                removeOnComplete: 100,
                removeOnFail: 500,
            },
        });

        this.instagramQueue = new Queue<OutreachJobData>('instagram-outreach', {
            connection: this.connection,
            defaultJobOptions: {
                attempts: 3,
                backoff: {
                    type: 'exponential',
                    delay: 60000,
                },
                removeOnComplete: 100,
                removeOnFail: 500,
            },
        });

        console.log('📬 Queue Service initialized');
    }

    /**
     * Add an outreach job to the appropriate queue
     */
    async addOutreachJob(data: OutreachJobData): Promise<Job<OutreachJobData>> {
        const queue = data.platform === 'LINKEDIN' ? this.linkedinQueue : this.instagramQueue;

        // Add random delay to mimic human behavior (30-120 seconds)
        const delay = Math.floor(Math.random() * 90000) + 30000;

        const job = await queue.add(`outreach-${data.leadId}`, data, {
            delay,
            jobId: `${data.campaignId}-${data.leadId}-${data.stepOrder}`,
        });

        console.log(`📨 Queued job: ${job.id} for ${data.platform} (delay: ${delay}ms)`);
        return job;
    }

    /**
     * Remove all jobs for a specific campaign
     */
    async removeJobsByCampaign(campaignId: string): Promise<void> {
        const linkedinJobs = await this.linkedinQueue.getJobs(['waiting', 'delayed']);
        const instagramJobs = await this.instagramQueue.getJobs(['waiting', 'delayed']);

        const allJobs = [...linkedinJobs, ...instagramJobs];

        for (const job of allJobs) {
            if (job.data.campaignId === campaignId) {
                await job.remove();
            }
        }

        console.log(`🗑️ Removed queued jobs for campaign: ${campaignId}`);
    }

    /**
     * Get queue statistics
     */
    async getQueueStats() {
        const [linkedinCounts, instagramCounts] = await Promise.all([
            this.linkedinQueue.getJobCounts(),
            this.instagramQueue.getJobCounts(),
        ]);

        return {
            linkedin: linkedinCounts,
            instagram: instagramCounts,
        };
    }

    /**
     * Get Redis connection for workers
     */
    getConnection(): IORedis {
        return this.connection.duplicate();
    }

    /**
     * Close all connections
     */
    async close(): Promise<void> {
        await this.linkedinQueue.close();
        await this.instagramQueue.close();
        await this.connection.quit();
    }
}
