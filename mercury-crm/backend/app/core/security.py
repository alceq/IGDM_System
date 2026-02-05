from cryptography.fernet import Fernet
import os

# Stub for security module
ENCRYPTION_KEY = os.getenv("ENCRYPTION_KEY", Fernet.generate_key().decode())
cipher_suite = Fernet(ENCRYPTION_KEY.encode())

def encrypt_field(text: str) -> str:
    if not text: return None
    return cipher_suite.encrypt(text.encode()).decode()

def decrypt_field(enc: str) -> str:
    if not enc: return None
    return cipher_suite.decrypt(enc.encode()).decode()
