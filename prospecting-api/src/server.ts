import app from './app';
import { config } from './config';
import { PrismaClient } from '@prisma/client';
import { QueueService } from './services/QueueService';

const prisma = new PrismaClient();
let queueService: QueueService | null = null;

async function main() {
    try {
        // Test database connection
        await prisma.$connect();
        console.log('✅ Database connected');

        // Initialize queue service
        try {
            queueService = new QueueService();
            console.log('✅ Queue service initialized');
        } catch (queueError) {
            console.warn('⚠️ Redis not available - queue features disabled');
        }

        // Start server
        app.listen(config.port, () => {
            console.log(`
🚀 Prospecting API Server Started
================================
📍 Port:          ${config.port}
🌍 Environment:   ${config.nodeEnv}
📊 Health:        http://localhost:${config.port}/health

📚 API Endpoints:
   POST   /api/auth/register
   POST   /api/auth/login
   GET    /api/auth/me

   GET    /api/campaigns
   POST   /api/campaigns
   GET    /api/campaigns/:id
   PUT    /api/campaigns/:id
   DELETE /api/campaigns/:id
   POST   /api/campaigns/:id/start
   POST   /api/campaigns/:id/stop

   GET    /api/leads
   GET    /api/leads/:id
   POST   /api/leads
   PUT    /api/leads/:id
   DELETE /api/leads/:id

   GET    /api/analytics/summary
   GET    /api/analytics/campaign/:id
   GET    /api/analytics/trends
      `);
        });
    } catch (error) {
        console.error('❌ Failed to start server:', error);
        process.exit(1);
    }
}

// Graceful shutdown
async function shutdown() {
    console.log('\n🛑 Shutting down gracefully...');

    if (queueService) {
        await queueService.close();
    }

    await prisma.$disconnect();
    process.exit(0);
}

process.on('SIGINT', shutdown);
process.on('SIGTERM', shutdown);

main();
