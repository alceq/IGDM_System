import { Router, Response, NextFunction } from 'express';
import { z } from 'zod';
import { AuthService } from '../../services/AuthService';
import { authMiddleware, AuthRequest } from '../middlewares/auth.middleware';

const router = Router();
const authService = new AuthService();

// Validation schemas
const registerSchema = z.object({
    email: z.string().email('Invalid email format'),
    password: z.string().min(8, 'Password must be at least 8 characters'),
    name: z.string().optional(),
});

const loginSchema = z.object({
    email: z.string().email('Invalid email format'),
    password: z.string().min(1, 'Password is required'),
});

/**
 * POST /api/auth/register
 * Register a new user
 */
router.post('/register', async (req: AuthRequest, res: Response, next: NextFunction) => {
    try {
        const data = registerSchema.parse(req.body);
        const result = await authService.register(data);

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
 * POST /api/auth/login
 * Login and get JWT token
 */
router.post('/login', async (req: AuthRequest, res: Response, next: NextFunction) => {
    try {
        const data = loginSchema.parse(req.body);
        const result = await authService.login(data);

        res.json({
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
 * GET /api/auth/me
 * Get current authenticated user (Protected)
 */
router.get('/me', authMiddleware, async (req: AuthRequest, res: Response, next: NextFunction) => {
    try {
        const user = await authService.getUserById(req.user!.id);

        res.json({
            success: true,
            data: { user },
        });
    } catch (error) {
        next(error);
    }
});

export default router;
