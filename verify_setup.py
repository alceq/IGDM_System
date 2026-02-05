import sys
import os
import secrets
from cryptography.fernet import Fernet

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), 'mercury-crm')))

try:
    from shared.security.encryption import CredentialEncryptor
except ImportError as e:
    print(f"Error importing modules: {e}")
    sys.exit(1)

def test_encryption():
    print("Testing Encryption Module...")
    
    # Generate a test key
    key = Fernet.generate_key().decode()
    encryptor = CredentialEncryptor([key])
    
    secret_data = "SuperSecretPassword123!"
    
    # Encrypt
    encrypted = encryptor.encrypt(secret_data)
    print(f"Original: {secret_data}")
    print(f"Encrypted: {encrypted}")
    
    assert encrypted != secret_data, "Encryption failed to obfuscate data"
    
    # Decrypt
    decrypted = encryptor.decrypt(encrypted)
    print(f"Decrypted: {decrypted}")
    
    assert decrypted == secret_data, "Decryption failed to recover data"
    
    # Rotation Test
    new_key = Fernet.generate_key().decode()
    # New encryptor with [new_key, old_key]
    rotator = CredentialEncryptor([new_key, key])
    
    # Can decrypt old token?
    decrypted_by_new = rotator.decrypt(encrypted)
    assert decrypted_by_new == secret_data, "Rotation decryption failed"
    
    # Rotate token
    rotated_token = rotator.rotate_token(encrypted)
    print(f"Rotated Token: {rotated_token}")
    
    # Should be different from original encrypted token (different IV or key)
    assert rotated_token != encrypted, "Token rotation didn't change the token"
    
    # Decrypt rotated token with new key only
    final_decrypt = CredentialEncryptor([new_key]).decrypt(rotated_token)
    assert final_decrypt == secret_data, "Final decryption after rotation failed"

    print("SUCCESS: Encryption module verified.")

if __name__ == "__main__":
    test_encryption()
