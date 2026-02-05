import crypto from 'crypto';
import { vaultService } from './VaultService';

export class EncryptionService {
    private algorithm = 'aes-256-gcm';
    private keyCache: Buffer | null = null;
    private keyRotationInterval = 30 * 24 * 60 * 60 * 1000; // 30 days
    private lastKeyFetch = 0;

    /**
     * Get the current Data Encryption Key (DEK)
     * In a real envelope encryption scenario, this would be decrypted by a Key Encryption Key (KEK) stored in Vault
     */
    private async getEncryptionKey(): Promise<Buffer> {
        const now = Date.now();

        // Refresh key from Vault every 30 days or if empty
        if (!this.keyCache || (now - this.lastKeyFetch > this.keyRotationInterval)) {
            let keyHex = await vaultService.getAppSecret('ENCRYPTION_KEY');

            if (!keyHex) {
                // Generate new key if none exists (Bootstrap)
                keyHex = crypto.randomBytes(32).toString('hex');
                await vaultService.writeSecret('app-config', { ENCRYPTION_KEY: keyHex });
            }

            this.keyCache = Buffer.from(keyHex!, 'hex');
            this.lastKeyFetch = now;
        }

        return this.keyCache!;
    }

    /**
     * Encrypt data using AES-256-GCM
     */
    async encrypt(text: string): Promise<string> {
        const key = await this.getEncryptionKey();
        const iv = crypto.randomBytes(16);
        const salt = crypto.randomBytes(64);

        // Derive key using PBKDF2 for added security per-record
        const derivedKey = crypto.pbkdf2Sync(key, salt, 100000, 32, 'sha512');

        const cipher = crypto.createCipheriv(this.algorithm, derivedKey, iv) as crypto.CipherGCM;

        let encrypted = cipher.update(text, 'utf8', 'hex');
        encrypted += cipher.final('hex');
        const authTag = cipher.getAuthTag();

        // Format: salt:iv:authTag:encryptedData
        return `${salt.toString('hex')}:${iv.toString('hex')}:${authTag.toString('hex')}:${encrypted}`;
    }

    /**
     * Decrypt data
     */
    async decrypt(encryptedText: string): Promise<string> {
        const [saltHex, ivHex, authTagHex, encrypted] = encryptedText.split(':');

        if (!saltHex || !ivHex || !authTagHex || !encrypted) {
            throw new Error('Invalid encrypted format');
        }

        const key = await this.getEncryptionKey();
        const salt = Buffer.from(saltHex, 'hex');
        const iv = Buffer.from(ivHex, 'hex');
        const authTag = Buffer.from(authTagHex, 'hex');

        const derivedKey = crypto.pbkdf2Sync(key, salt, 100000, 32, 'sha512');

        const decipher = crypto.createDecipheriv(this.algorithm, derivedKey, iv) as crypto.DecipherGCM;
        decipher.setAuthTag(authTag);

        let decrypted = decipher.update(encrypted, 'hex', 'utf8');
        decrypted += decipher.final('utf8');

        return decrypted;
    }
}

export const encryptionService = new EncryptionService();
