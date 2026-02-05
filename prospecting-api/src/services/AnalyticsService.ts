import { PrismaClient } from '@prisma/client';
import { NotFound } from '../api/middlewares/error.middleware';

const prisma = new PrismaClient();

/**
 * Analytics Service
 * Provides analytics and statistics for campaigns and leads
 */
export class AnalyticsService {
    /**
     * Get overall summary for user
     */
    async getSummary(userId: string) {
        // Get all campaigns
        const campaigns = await prisma.campaign.findMany({
            where: { userId },
            include: {
                _count: { select: { leads: true } },
            },
        });

        // Get lead status breakdown
        const campaignIds = campaigns.map((c) => c.id);

        const leadStats = await prisma.lead.groupBy({
            by: ['status'],
            where: { campaignId: { in: campaignIds } },
            _count: true,
        });

        const statusCounts = leadStats.reduce((acc, stat) => {
            acc[stat.status.toLowerCase()] = stat._count;
            return acc;
        }, {} as Record<string, number>);

        const totalLeads = Object.values(statusCounts).reduce((a, b) => a + b, 0);
        const connected = statusCounts.connected || 0;
        const replied = statusCounts.replied || 0;

        return {
            totalCampaigns: campaigns.length,
            activeCampaigns: campaigns.filter((c) => c.status === 'RUNNING').length,
            totalLeads,
            pending: statusCounts.pending || 0,
            connected,
            replied,
            failed: statusCounts.failed || 0,
            replyRate: connected > 0 ? Math.round((replied / connected) * 100) : 0,
        };
    }

    /**
     * Get analytics for a specific campaign
     */
    async getCampaignAnalytics(userId: string, campaignId: string) {
        const campaign = await prisma.campaign.findFirst({
            where: { id: campaignId, userId },
            include: {
                sequence: { orderBy: { order: 'asc' } },
            },
        });

        if (!campaign) {
            throw NotFound('Campaign not found');
        }

        // Get lead breakdown by status
        const leadStats = await prisma.lead.groupBy({
            by: ['status'],
            where: { campaignId },
            _count: true,
        });

        const leads = {
            total: 0,
            pending: 0,
            connected: 0,
            replied: 0,
            failed: 0,
        };

        for (const stat of leadStats) {
            leads.total += stat._count;
            const key = stat.status.toLowerCase() as keyof typeof leads;
            if (key in leads) {
                leads[key] = stat._count;
            }
        }

        return {
            campaignId: campaign.id,
            campaignName: campaign.name,
            platform: campaign.platform,
            status: campaign.status,
            sequenceSteps: campaign.sequence.length,
            leads,
            replyRate: leads.connected > 0 ? Math.round((leads.replied / leads.connected) * 100) : 0,
        };
    }

    /**
     * Get trend data (placeholder for future)
     */
    async getTrends(userId: string, days: number = 30) {
        return {
            period: `Last ${days} days`,
            message: 'Trend data coming soon',
        };
    }
}
