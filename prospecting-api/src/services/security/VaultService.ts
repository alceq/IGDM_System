import vault from 'node-vault';

export class VaultService {
    private client;
    private isConnected = false;

    constructor() {
        this.client = vault({
            endpoint: process.env.VAULT_ADDR || 'http://127.0.0.1:8200',
            token: process.env.VAULT_TOKEN || 'root',
        });
    }

    async initialize() {
        try {
            // Check status
            await this.client.health();
            this.isConnected = true;
            console.log('✅ Vault connection established');

            // Ensure secret engine is enabled
            await this.ensureSecretEngine();
        } catch (error) {
            console.error('❌ Failed to connect to Vault:', error);
            // In dev mode we might proceed without Vault, but in prod this is critical
            if (process.env.NODE_ENV === 'production') {
                throw error;
            }
        }
    }

    private async ensureSecretEngine() {
        try {
            const mounts = await this.client.mounts();
            if (!mounts['shadow/']) {
                await this.client.mount({
                    mount_point: 'shadow',
                    type: 'kv',
                    options: { version: '2' },
                });
                console.log('🔒 Initialized "shadow" secret engine');
            }
        } catch (error) {
            // Mount might already exist or permission denied
            console.log('⚠️ Could not mount secret engine (might already exist)');
        }
    }

    async writeSecret(path: string, data: any) {
        if (!this.isConnected) await this.initialize();
        try {
            await this.client.write(`shadow/data/${path}`, { data });
            return true;
        } catch (error) {
            console.error(`Error writing secret to ${path}:`, error);
            return false;
        }
    }

    async readSecret(path: string) {
        if (!this.isConnected) await this.initialize();
        try {
            const secret = await this.client.read(`shadow/data/${path}`);
            return secret.data.data;
        } catch (error) {
            console.error(`Error reading secret from ${path}:`, error);
            return null;
        }
    }

    async getAppSecret(key: string): Promise<string | null> {
        const secrets = await this.readSecret('app-config');
        return secrets ? secrets[key] : null;
    }
}

export const vaultService = new VaultService();
