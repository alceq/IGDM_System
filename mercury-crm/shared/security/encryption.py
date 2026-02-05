import os
import time
import base64
import json
from typing import Any, Optional, Dict
import functools

import hvac
from cryptography.fernet import Fernet, MultiFernet
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from sqlalchemy.types import TypeDecorator, String
from sqlalchemy.ext.mutable import Mutable

class VaultManager:
    """
    Manages interactions with HashiCorp Vault.
    Assumes VAULT_ADDR and VAULT_TOKEN (or other auth method) are set in environment.
    """
    def __init__(self, mount_point: str = "secret"):
        self.client = hvac.Client(
            url=os.getenv("VAULT_ADDR", "http://localhost:8200"),
            token=os.getenv("VAULT_TOKEN")
        )
        self.mount_point = mount_point
        self._ensure_authenticated()

    def _ensure_authenticated(self):
        if not self.client.is_authenticated():
             # Implement robust auth logic here (e.g., AppRole, K8s auth)
             # For now, we rely on token or basic check
             pass

    def get_secret(self, path: str) -> Dict[str, Any]:
        """Retrieve a secret from Vault."""
        try:
            read_response = self.client.secrets.kv.v2.read_secret_version(
                path=path,
                mount_point=self.mount_point
            )
            return read_response['data']['data']
        except Exception as e:
            # Log error properly in production
            print(f"Error reading secret {path}: {e}")
            raise

    def set_secret(self, path: str, secret_data: Dict[str, Any]):
        """Write a secret to Vault."""
        try:
            self.client.secrets.kv.v2.create_or_update_secret(
                path=path,
                secret=secret_data,
                mount_point=self.mount_point
            )
        except Exception as e:
            print(f"Error writing secret {path}: {e}")
            raise

class CredentialEncryptor:
    """
    Handles encryption and decryption of sensitive data.
    Uses a rotating list of Fernet keys for field-level encryption.
    Uses AES-256-GCM for raw credential blobs if needed.
    """
    def __init__(self, keys: list[str]):
        """
        :param keys: List of base64-encoded 32-byte keys. 
                     The first key is used for encryption. 
                     All keys are tried for decryption.
        """
        self.fernet = MultiFernet([Fernet(k) for k in keys])

    def encrypt(self, data: str) -> str:
        if not data:
            return None
        return self.fernet.encrypt(data.encode()).decode()

    def decrypt(self, token: str) -> str:
        if not token:
            return None
        return self.fernet.decrypt(token.encode()).decode()

    def rotate_token(self, token: str) -> str:
        """Re-encrypts the token with the primary (first) key."""
        return self.fernet.rotate(token.encode()).decode()


# SQLAlchemy Integration

class EncryptedString(TypeDecorator):
    """
    SQLAlchemy type for storing encrypted strings.
    """
    impl = String
    cache_ok = True

    def __init__(self, encryptor: CredentialEncryptor, **kwargs):
        self.encryptor = encryptor
        super().__init__(**kwargs)

    def process_bind_param(self, value, dialect):
        if value is not None:
            return self.encryptor.encrypt(value)
        return None

    def process_result_value(self, value, dialect):
        if value is not None:
            return self.encryptor.decrypt(value)
        return None


def get_global_encryptor() -> CredentialEncryptor:
    """
    Factory to get the global encryptor instance.
    In a real app, keys should be fetched from Vault or env vars on startup.
    For dev demo, we generate a key if not present.
    """
    # DEMO ONLY: In prod, fetch from Vault
    key = os.getenv("ENCRYPTION_KEY", Fernet.generate_key().decode())
    return CredentialEncryptor([key])


def encrypt_field(encryptor: Optional[CredentialEncryptor] = None):
    """
    Helper to create the SQLAlchemy column type with an encryptor.
    If no encryptor provided, uses the global one.
    """
    if encryptor is None:
        encryptor = get_global_encryptor()
    return EncryptedString(encryptor)
