import { PrismaClient, Status, LeadStatus } from '@prisma/client';
import { NotFound, BadRequest } from '../api/middlewares/error.middleware';
import { QueueService } from './QueueService';
import { CreateCampaignInput, UpdateCampaignInput, CreateStepInput } from '../models/types';

const prisma = new PrismaClient();

/**
 * Campaign Service
 * Handles all campaign-related business logic including Step sequence management
 */
export class CampaignService {
    private queueService: QueueService | null = null;

    constructor() {
        try {
            this.queueService = new QueueService();
        } catch (error) {
            console.warn('⚠️ Queue service not available');
        }
    }

    /**
     * Create a new campaign with message sequence (Steps)
     */
    async create(userId: string, input: CreateCampaignInput) {
        const { name, platform, sequence } = input;

        // Create campaign with nested Steps in a transaction
        const campaign = await prisma.campaign.create({
            data: {
                name,
                platform,
                userId,
                status: Status.DRAFT,
                sequence: {
                    create: sequence.map((step) => ({
                        order: step.order,
                        message: step.message,
                        delay: step.delay,
                    })),
                },
            },
            include: {
                sequence: {
                    orderBy: { order: 'asc' },
                },
                _count: {
                    select: { leads: true },
                },
            },
        });

        return campaign;
    }

    /**
     * List all campaigns for a user
     */
    async list(userId: string) {
        return prisma.campaign.findMany({
            where: { userId },
            include: {
                sequence: {
                    orderBy: { order: 'asc' },
                },
                _count: {
                    select: { leads: true },
                },
            },
            orderBy: { createdAt: 'desc' },
        });
    }

    /**
     * Get campaign by ID with full details
     */
    async getById(userId: string, campaignId: string) {
        const campaign = await prisma.campaign.findFirst({
            where: { id: campaignId, userId },
            include: {
                sequence: {
                    orderBy: { order: 'asc' },
                },
                leads: {
                    take: 50,
                    orderBy: { createdAt: 'desc' },
                },
                _count: {
                    select: { leads: true },
                },
            },
        });

        if (!campaign) {
            throw NotFound('Campaign not found');
        }

        return campaign;
    }

    /**
     * Update campaign and optionally replace Steps
     */
    async update(userId: string, campaignId: string, input: UpdateCampaignInput) {
        const campaign = await this.getById(userId, campaignId);

        // If sequence is provided, delete old steps and create new ones
        if (input.sequence) {
            await prisma.$transaction([
                // Delete existing steps
                prisma.step.deleteMany({
                    where: { campaignId },
                }),
                // Update campaign with new steps
                prisma.campaign.update({
                    where: { id: campaignId },
                    data: {
                        name: input.name,
                        status: input.status,
                        sequence: {
                            create: input.sequence.map((step) => ({
                                order: step.order,
                                message: step.message,
                                delay: step.delay,
                            })),
                        },
                    },
                }),
            ]);
        } else {
            // Just update campaign fields
            await prisma.campaign.update({
                where: { id: campaignId },
                data: {
                    name: input.name,
                    status: input.status,
                },
            });
        }

        // Return updated campaign
        return this.getById(userId, campaignId);
    }

    /**
     * Delete campaign (cascades to Steps and Leads)
     */
    async delete(userId: string, campaignId: string) {
        await this.getById(userId, campaignId); // Verify ownership

        await prisma.campaign.delete({
            where: { id: campaignId },
        });

        return { deleted: true };
    }

    /**
     * Start campaign - sets status to RUNNING and queues jobs
     */
    async start(userId: string, campaignId: string) {
        const campaign = await prisma.campaign.findFirst({
            where: { id: campaignId, userId },
            include: {
                sequence: { orderBy: { order: 'asc' } },
                leads: { where: { status: LeadStatus.PENDING } },
            },
        });

        if (!campaign) {
            throw NotFound('Campaign not found');
        }

        if (campaign.sequence.length === 0) {
            throw BadRequest('Cannot start: Campaign has no message sequence');
        }

        if (campaign.leads.length === 0) {
            throw BadRequest('Cannot start: Campaign has no pending leads');
        }

        // Queue first step for each pending lead
        if (this.queueService) {
            const firstStep = campaign.sequence[0];

            for (const lead of campaign.leads) {
                await this.queueService.addOutreachJob({
                    campaignId: campaign.id,
                    leadId: lead.id,
                    stepOrder: firstStep.order,
                    platform: campaign.platform,
                    message: firstStep.message,
                });
            }
        }

        // Update status to RUNNING
        return prisma.campaign.update({
            where: { id: campaignId },
            data: { status: Status.RUNNING },
            include: {
                sequence: { orderBy: { order: 'asc' } },
                _count: { select: { leads: true } },
            },
        });
    }

    /**
     * Stop campaign - sets status to PAUSED
     */
    async stop(userId: string, campaignId: string) {
        await this.getById(userId, campaignId); // Verify ownership

        // Remove pending jobs from queue
        if (this.queueService) {
            await this.queueService.removeJobsByCampaign(campaignId);
        }

        return prisma.campaign.update({
            where: { id: campaignId },
            data: { status: Status.PAUSED },
            include: {
                sequence: { orderBy: { order: 'asc' } },
                _count: { select: { leads: true } },
            },
        });
    }
}
