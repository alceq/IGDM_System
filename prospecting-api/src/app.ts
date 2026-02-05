import express, { Application } from 'express';
import cors from 'cors';
import helmet from 'helmet';
import morgan from 'morgan';
import { config } from './config';

// Import routes
import authRoutes from './api/routes/auth.routes';
import campaignsRoutes from './api/routes/campaigns.routes';
import leadsRoutes from './api/routes/leads.routes';
import analyticsRoutes from './api/routes/analytics.routes';

// Import middleware
import { errorMiddleware, notFoundMiddleware } from './api/middlewares/error.middleware';

const app: Application = express();

// ===========================================
// MIDDLEWARE
// ===========================================

// Security headers
app.use(helmet());

// CORS
app.use(cors({
    origin: process.env.CORS_ORIGIN || '*',
    credentials: true,
}));

// Request logging
if (config.nodeEnv !== 'test') {
    app.use(morgan('dev'));
}

// Body parsing
app.use(express.json({ limit: '10mb' }));
app.use(express.urlencoded({ extended: true }));

// ===========================================
// HEALTH CHECK
// ===========================================

app.get('/health', (req, res) => {
    res.json({
        status: 'ok',
        timestamp: new Date().toISOString(),
        uptime: process.uptime(),
    });
});

// ===========================================
// API ROUTES
// ===========================================

app.use('/api/auth', authRoutes);
app.use('/api/campaigns', campaignsRoutes);
app.use('/api/leads', leadsRoutes);
app.use('/api/analytics', analyticsRoutes);

// ===========================================
// ERROR HANDLING
// ===========================================

app.use(notFoundMiddleware);
app.use(errorMiddleware);

export default app;
