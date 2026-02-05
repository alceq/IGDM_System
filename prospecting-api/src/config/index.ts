import dotenv from 'dotenv';
dotenv.config();

export const config = {
    // Server
    port: parseInt(process.env.PORT || '3001', 10),
    nodeEnv: process.env.NODE_ENV || 'development',

    // Database
    databaseUrl: process.env.DATABASE_URL!,

    // Redis
    redisUrl: process.env.REDIS_URL || 'redis://localhost:6379',

    // JWT
    jwt: {
        secret: process.env.JWT_SECRET!,
        expiresIn: process.env.JWT_EXPIRES_IN || '7d',
        refreshExpiresIn: process.env.JWT_REFRESH_EXPIRES_IN || '30d',
    },

    // Encryption (for storing credentials)
    encryptionKey: process.env.ENCRYPTION_KEY!,

    // Rate Limits
    limits: {
        instagram: {
            dailyDm: parseInt(process.env.INSTAGRAM_DAILY_DM_LIMIT || '30', 10),
            dailyFollow: parseInt(process.env.INSTAGRAM_DAILY_FOLLOW_LIMIT || '50', 10),
        },
        linkedin: {
            dailyConnection: parseInt(process.env.LINKEDIN_DAILY_CONNECTION_LIMIT || '50', 10),
            dailyMessage: parseInt(process.env.LINKEDIN_DAILY_MESSAGE_LIMIT || '50', 10),
        },
    },

    // Warmup
    warmup: {
        days: parseInt(process.env.WARMUP_DAYS || '7', 10),
        startPercentage: parseInt(process.env.WARMUP_START_PERCENTAGE || '20', 10),
    },
};

// Validate required env vars
const requiredEnvVars = ['DATABASE_URL', 'JWT_SECRET', 'ENCRYPTION_KEY'];
for (const envVar of requiredEnvVars) {
    if (!process.env[envVar]) {
        throw new Error(`Missing required environment variable: ${envVar}`);
    }
}

export default config;
