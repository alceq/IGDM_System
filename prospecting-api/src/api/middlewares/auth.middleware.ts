import { Request, Response, NextFunction } from 'express';
import jwt from 'jsonwebtoken';
import { config } from '../../config';
import { PrismaClient } from '@prisma/client';

const prisma = new PrismaClient();

export interface AuthRequest extends Request {
    user?: {
        id: string;
        email: string;
    };
}

interface JwtPayload {
    userId: string;
    email: string;
}

/**
 * JWT Authentication Middleware
 * Verifies the token and attaches user to request
 */
export const authMiddleware = async (
    req: AuthRequest,
    res: Response,
    next: NextFunction
) => {
    try {
        const authHeader = req.headers.authorization;

        if (!authHeader || !authHeader.startsWith('Bearer ')) {
            return res.status(401).json({
                success: false,
                error: { message: 'No token provided' },
            });
        }

        const token = authHeader.split(' ')[1];

        try {
            const decoded = jwt.verify(token, config.jwt.secret) as JwtPayload;

            // Verify user still exists
            const user = await prisma.user.findUnique({
                where: { id: decoded.userId },
                select: { id: true, email: true },
            });

            if (!user) {
                return res.status(401).json({
                    success: false,
                    error: { message: 'User not found' },
                });
            }

            req.user = {
                id: user.id,
                email: user.email,
            };

            next();
        } catch (jwtError) {
            return res.status(401).json({
                success: false,
                error: { message: 'Invalid or expired token' },
            });
        }
    } catch (error) {
        next(error);
    }
};
