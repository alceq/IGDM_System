import { Request, Response, NextFunction } from 'express';

export interface AppError extends Error {
    statusCode?: number;
    isOperational?: boolean;
}

/**
 * Global Error Handler Middleware
 */
export const errorMiddleware = (
    err: AppError,
    req: Request,
    res: Response,
    next: NextFunction
) => {
    const statusCode = err.statusCode || 500;
    const message = err.message || 'Internal Server Error';

    // Log error
    console.error(`[ERROR] ${req.method} ${req.path} - ${statusCode}: ${message}`);
    if (process.env.NODE_ENV === 'development') {
        console.error(err.stack);
    }

    res.status(statusCode).json({
        success: false,
        error: {
            message,
            ...(process.env.NODE_ENV === 'development' && { stack: err.stack }),
        },
    });
};

/**
 * 404 Not Found Handler
 */
export const notFoundMiddleware = (req: Request, res: Response) => {
    res.status(404).json({
        success: false,
        error: {
            message: `Route not found: ${req.method} ${req.originalUrl}`,
        },
    });
};

/**
 * Custom API Error class
 */
export class ApiError extends Error {
    statusCode: number;
    isOperational: boolean;

    constructor(message: string, statusCode: number = 500) {
        super(message);
        this.statusCode = statusCode;
        this.isOperational = true;
        Error.captureStackTrace(this, this.constructor);
    }
}

// Error factory functions
export const BadRequest = (message: string) => new ApiError(message, 400);
export const Unauthorized = (message: string = 'Unauthorized') => new ApiError(message, 401);
export const Forbidden = (message: string = 'Forbidden') => new ApiError(message, 403);
export const NotFound = (message: string = 'Not Found') => new ApiError(message, 404);
export const Conflict = (message: string) => new ApiError(message, 409);
