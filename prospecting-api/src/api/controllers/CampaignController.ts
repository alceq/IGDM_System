import { Request, Response, NextFunction } from 'express';
import { z } from 'zod';
import { CampaignService } from '../../services/CampaignService';
import { AuthRequest } from '../middlewares/auth.middleware';

const campaignService = new CampaignService();

// Validation schemas
const stepSchema = z.object({
    order: z.number().int().min(1),
    message: z.string().min(1, 'Message is required'),
    delay: z.number().int().min(0), // Hours
});

const createCampaignSchema = z.object({
    name: z.string().min(1, 'Name is required'),
    platform: z.enum(['LINKEDIN', 'INSTAGRAM']),
    sequence: z.array(stepSchema).min(1, 'At least one step is required'),
});

const updateCampaignSchema = z.object({
    name: z.string().min(1).optional(),
    status: z.enum(['DRAFT', 'RUNNING', 'PAUSED', 'COMPLETED']).optional(),
    sequence: z.array(stepSchema).optional(),
});

/**
 * Campaign Controller
 * Handles HTTP requests for campaign operations
 */
export class CampaignController {
    /**
     * POST /api/campaigns
     * Create a new campaign with message sequence
     */
    async create(req: AuthRequest, res: Response, next: NextFunction) {
        try {
            const data = createCampaignSchema.parse(req.body);
            const campaign = await campaignService.create(req.user!.id, data);

            res.status(201).json({
                success: true,
                data: { campaign },
            });
        } catch (error: any) {
            if (error instanceof z.ZodError) {
                return res.status(400).json({
                    success: false,
                    error: { message: 'Validation error', details: error.errors },
                });
            }
            next(error);
        }
    }

    /**
     * GET /api/campaigns
     * List all campaigns for user
     */
    async list(req: AuthRequest, res: Response, next: NextFunction) {
        try {
            const campaigns = await campaignService.list(req.user!.id);

            res.json({
                success: true,
                data: { campaigns },
            });
        } catch (error) {
            next(error);
        }
    }

    /**
     * GET /api/campaigns/:id
     * Get campaign with sequence and lead count
     */
    async getById(req: AuthRequest, res: Response, next: NextFunction) {
        try {
            const campaign = await campaignService.getById(req.user!.id, req.params.id);

            res.json({
                success: true,
                data: { campaign },
            });
        } catch (error) {
            next(error);
        }
    }

    /**
     * PUT /api/campaigns/:id
     * Update campaign and optionally its sequence
     */
    async update(req: AuthRequest, res: Response, next: NextFunction) {
        try {
            const data = updateCampaignSchema.parse(req.body);
            const campaign = await campaignService.update(req.user!.id, req.params.id, data);

            res.json({
                success: true,
                data: { campaign },
            });
        } catch (error: any) {
            if (error instanceof z.ZodError) {
                return res.status(400).json({
                    success: false,
                    error: { message: 'Validation error', details: error.errors },
                });
            }
            next(error);
        }
    }

    /**
     * DELETE /api/campaigns/:id
     * Delete campaign and all related data
     */
    async delete(req: AuthRequest, res: Response, next: NextFunction) {
        try {
            await campaignService.delete(req.user!.id, req.params.id);

            res.json({
                success: true,
                data: { deleted: true },
            });
        } catch (error) {
            next(error);
        }
    }

    /**
     * POST /api/campaigns/:id/start
     * Start the campaign - sets status to RUNNING
     */
    async start(req: AuthRequest, res: Response, next: NextFunction) {
        try {
            const campaign = await campaignService.start(req.user!.id, req.params.id);

            res.json({
                success: true,
                data: { campaign, message: 'Campaign started. Jobs are being queued.' },
            });
        } catch (error) {
            next(error);
        }
    }

    /**
     * POST /api/campaigns/:id/stop
     * Stop/pause the campaign
     */
    async stop(req: AuthRequest, res: Response, next: NextFunction) {
        try {
            const campaign = await campaignService.stop(req.user!.id, req.params.id);

            res.json({
                success: true,
                data: { campaign, message: 'Campaign stopped.' },
            });
        } catch (error) {
            next(error);
        }
    }
}

export default new CampaignController();
