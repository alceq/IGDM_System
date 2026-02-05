import { Router, Response, NextFunction } from 'express';
import { z } from 'zod';
import { LeadService } from '../../services/LeadService';
import { authMiddleware, AuthRequest } from '../middlewares/auth.middleware';
import { LeadStatus } from '@prisma/client';

const router = Router();
const leadService = new LeadService();

// All routes require authentication
router.use(authMiddleware);

// Validation schemas
const addLeadsSchema = z.object({
    campaignId: z.string().min(1),
    leads: z.array(z.object({
        profileUrl: z.string().url(),
        name: z.string().min(1),
    })).min(1),
});

/**
 * GET /api/leads
 * List all leads (optionally filter by campaign)
 */
router.get('/', async (req: AuthRequest, res: Response, next: NextFunction) => {
    try {
        const { campaignId, status, limit, offset } = req.query;

        const result = await leadService.list(req.user!.id, {
            campaignId: campaignId as string,
            status: status as LeadStatus,
            limit: limit ? parseInt(limit as string) : 100,
            offset: offset ? parseInt(offset as string) : 0,
        });

        res.json({
            success: true,
            data: result,
        });
    } catch (error) {
        next(error);
    }
});

/**
 * GET /api/leads/:id
 * Get lead details
 */
router.get('/:id', async (req: AuthRequest, res: Response, next: NextFunction) => {
    try {
        const lead = await leadService.getById(req.user!.id, req.params.id);

        res.json({
            success: true,
            data: { lead },
        });
    } catch (error) {
        next(error);
    }
});

/**
 * POST /api/leads
 * Add leads to a campaign
 */
router.post('/', async (req: AuthRequest, res: Response, next: NextFunction) => {
    try {
        const data = addLeadsSchema.parse(req.body);
        const result = await leadService.addToCampaign(req.user!.id, data.campaignId, data.leads);

        res.status(201).json({
            success: true,
            data: result,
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
});

/**
 * PUT /api/leads/:id
 * Update lead
 */
router.put('/:id', async (req: AuthRequest, res: Response, next: NextFunction) => {
    try {
        const { name, status } = req.body;
        const lead = await leadService.update(req.user!.id, req.params.id, { name, status });

        res.json({
            success: true,
            data: { lead },
        });
    } catch (error) {
        next(error);
    }
});

/**
 * DELETE /api/leads/:id
 * Delete a lead
 */
router.delete('/:id', async (req: AuthRequest, res: Response, next: NextFunction) => {
    try {
        await leadService.delete(req.user!.id, req.params.id);

        res.json({
            success: true,
            data: { deleted: true },
        });
    } catch (error) {
        next(error);
    }
});

export default router;
