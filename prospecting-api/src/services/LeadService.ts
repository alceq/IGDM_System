import { PrismaClient, LeadStatus } from '@prisma/client';
import { NotFound } from '../api/middlewares/error.middleware';
import { CreateLeadInput, UpdateLeadInput } from '../models/types';

const prisma = new PrismaClient();

/**
 * Lead Service
 * Handles all lead-related business logic
 */
export class LeadService {
    /**
     * List leads with optional filtering by campaign
     */
    async list(userId: string, options: {
        campaignId?: string;
        status?: LeadStatus;
        limit?: number;
        offset?: number;
    }) {
        const { campaignId, status, limit = 100, offset = 0 } = options;

        // Build where clause
        const where: any = {
            campaign: { userId },
        };

        if (campaignId) {
            where.campaignId = campaignId;
        }

        if (status) {
            where.status = status;
        }

        const [leads, total] = await Promise.all([
            prisma.lead.findMany({
                where,
                include: {
                    campaign: {
                        select: { id: true, name: true, platform: true },
                    },
                },
                orderBy: { createdAt: 'desc' },
                take: limit,
                skip: offset,
            }),
            prisma.lead.count({ where }),
        ]);

        return { leads, total, limit, offset };
    }

    /**
     * Get lead by ID
     */
    async getById(userId: string, leadId: string) {
        const lead = await prisma.lead.findFirst({
            where: { id: leadId },
            include: {
                campaign: {
                    select: { id: true, name: true, platform: true, userId: true },
                },
            },
        });

        if (!lead || lead.campaign.userId !== userId) {
            throw NotFound('Lead not found');
        }

        return lead;
    }

    /**
     * Add leads to a campaign
     */
    async addToCampaign(userId: string, campaignId: string, leads: CreateLeadInput[]) {
        // Verify campaign belongs to user
        const campaign = await prisma.campaign.findFirst({
            where: { id: campaignId, userId },
        });

        if (!campaign) {
            throw NotFound('Campaign not found');
        }

        // Create leads, skip duplicates by profileUrl
        const result = await prisma.lead.createMany({
            data: leads.map((lead) => ({
                campaignId,
                profileUrl: lead.profileUrl,
                name: lead.name,
                status: LeadStatus.PENDING,
            })),
            skipDuplicates: true,
        });

        return { added: result.count, campaignId };
    }

    /**
     * Update lead
     */
    async update(userId: string, leadId: string, data: UpdateLeadInput) {
        await this.getById(userId, leadId); // Verify ownership

        return prisma.lead.update({
            where: { id: leadId },
            data,
        });
    }

    /**
     * Delete lead
     */
    async delete(userId: string, leadId: string) {
        await this.getById(userId, leadId); // Verify ownership

        await prisma.lead.delete({
            where: { id: leadId },
        });

        return { deleted: true };
    }

    /**
     * Update lead status (for workers)
     */
    async updateStatus(leadId: string, status: LeadStatus) {
        return prisma.lead.update({
            where: { id: leadId },
            data: { status },
        });
    }
}
