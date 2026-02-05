/**
 * Workers Entry Point
 * Starts all bot workers for processing outreach jobs
 */

import { startInstagramWorker, InstagramWorker } from './instagram.worker';

let instagramWorker: InstagramWorker | null = null;

/**
 * Start all workers
 */
export async function startWorkers(): Promise<void> {
    console.log('🤖 Starting bot workers...\n');

    // Start Instagram worker
    try {
        instagramWorker = await startInstagramWorker();
    } catch (error) {
        console.error('Failed to start Instagram worker:', error);
    }

    console.log('\n✅ All workers started');
}

/**
 * Stop all workers gracefully
 */
export async function stopWorkers(): Promise<void> {
    console.log('🛑 Stopping workers...');

    if (instagramWorker) {
        await instagramWorker.close();
    }

    console.log('✅ All workers stopped');
}

// Handle shutdown signals
process.on('SIGINT', async () => {
    await stopWorkers();
    process.exit(0);
});

process.on('SIGTERM', async () => {
    await stopWorkers();
    process.exit(0);
});

// Run if executed directly
if (require.main === module) {
    startWorkers().catch(console.error);
}
