import { Router, Response, NextFunction } from 'express';
import { AnalyticsService } from '../../services/AnalyticsService';
import { authMiddleware, AuthRequest } from '../middlewares/auth.middleware';

const router = Router();
const analyticsService = new AnalyticsService();

// All routes require authentication
router.use(authMiddleware);

/**
 * GET /api/analytics/summary
 * Get general analytics summary
 */
router.get('/summary', async (req: AuthRequest, res: Response, next: NextFunction) => {
    try {
        const summary = await analyticsService.getSummary(req.user!.id);

        res.json({
            success: true,
            data: { summary },
        });
    } catch (error) {
        next(error);
    }
});

/**
 * GET /api/analytics/campaign/:id
 * Get analytics for specific campaign
 */
router.get('/campaign/:id', async (req: AuthRequest, res: Response, next: NextFunction) => {
    try {
        const analytics = await analyticsService.getCampaignAnalytics(req.user!.id, req.params.id);

        res.json({
            success: true,
            data: { analytics },
        });
    } catch (error) {
        next(error);
    }
});

/**
 * GET /api/analytics/trends
 * Get trend data over time
 */
router.get('/trends', async (req: AuthRequest, res: Response, next: NextFunction) => {
    try {
        const { days = '30' } = req.query;
        const trends = await analyticsService.getTrends(req.user!.id, parseInt(days as string));

        res.json({
            success: true,
            data: { trends },
        });
    } catch (error) {
        next(error);
    }
});

export default router;
