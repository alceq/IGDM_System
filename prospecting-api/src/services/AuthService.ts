import { PrismaClient } from '@prisma/client';
import jwt from 'jsonwebtoken';
import bcrypt from 'bcryptjs';
import { config } from '../config';
import { Conflict, Unauthorized, BadRequest } from '../api/middlewares/error.middleware';

const prisma = new PrismaClient();

interface RegisterInput {
    email: string;
    password: string;
    name?: string;
}

interface LoginInput {
    email: string;
    password: string;
}

/**
 * Authentication Service
 * Handles user registration, login, and token management
 */
export class AuthService {
    /**
     * Register a new user
     */
    async register(input: RegisterInput) {
        const { email, password, name } = input;

        // Check if user exists
        const existingUser = await prisma.user.findUnique({
            where: { email: email.toLowerCase() },
        });

        if (existingUser) {
            throw Conflict('Email already registered');
        }

        if (password.length < 8) {
            throw BadRequest('Password must be at least 8 characters');
        }

        // Create user with hashed password
        const hashedPassword = await bcrypt.hash(password, 12);

        const user = await prisma.user.create({
            data: {
                email: email.toLowerCase(),
                password: hashedPassword,
                name,
            },
        });

        return this.generateAuthResponse(user);
    }

    /**
     * Login user
     */
    async login(input: LoginInput) {
        const { email, password } = input;

        const user = await prisma.user.findUnique({
            where: { email: email.toLowerCase() },
        });

        if (!user) {
            throw Unauthorized('Invalid email or password');
        }

        const isValid = await bcrypt.compare(password, user.password);

        if (!isValid) {
            throw Unauthorized('Invalid email or password');
        }

        return this.generateAuthResponse(user);
    }

    /**
     * Get user by ID
     */
    async getUserById(userId: string) {
        return prisma.user.findUnique({
            where: { id: userId },
            select: {
                id: true,
                email: true,
                name: true,
                createdAt: true,
            },
        });
    }

    /**
     * Generate JWT token and auth response
     */
    private generateAuthResponse(user: { id: string; email: string; name: string | null }) {
        const payload = {
            userId: user.id,
            email: user.email,
        };

        const token = jwt.sign(payload, config.jwt.secret, {
            expiresIn: config.jwt.expiresIn as string | number,
        } as jwt.SignOptions);

        return {
            user: {
                id: user.id,
                email: user.email,
                name: user.name,
            },
            token,
        };
    }
}
