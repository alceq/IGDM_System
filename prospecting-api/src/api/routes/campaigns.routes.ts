import { Router } from 'express';
import campaignController from '../controllers/CampaignController';
import { authMiddleware } from '../middlewares/auth.middleware';

const router = Router();

// All routes require authentication
router.use(authMiddleware);

// Campaign CRUD
router.post('/', campaignController.create.bind(campaignController));
router.get('/', campaignController.list.bind(campaignController));
router.get('/:id', campaignController.getById.bind(campaignController));
router.put('/:id', campaignController.update.bind(campaignController));
router.delete('/:id', campaignController.delete.bind(campaignController));

// Campaign actions
router.post('/:id/start', campaignController.start.bind(campaignController));
router.post('/:id/stop', campaignController.stop.bind(campaignController));

export default router;
