"""Encryption and credential masking for AICall telephony and external credentials.

Provides authenticated AES-128-CBC + HMAC-SHA256 (Fernet / MultiFernet) encryption at rest
for sensitive telephony credentials (e.g., Vobiz / Twilio / Telnyx auth tokens, webhook
secrets, CRM API keys), multi-key rotation, backward-compatibility with unencrypted legacy
rows, and safe credential masking for console and API responses.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
import secrets
from typing import List, Optional
from loguru import logger

try:
    from cryptography.fernet import Fernet, MultiFernet, InvalidToken
    _HAS_CRYPTOGRAPHY = True
except ImportError:
    Fernet = None  # type: ignore
    MultiFernet = None  # type: ignore
    InvalidToken = Exception  # type: ignore
    _HAS_CRYPTOGRAPHY = False

_MAGIC_PREFIX = "enc:v1:"


def _get_all_keys() -> List[str]:
    """Return all configured encryption keys in order of priority (primary first, then rotated/previous keys)."""
    keys: List[str] = []

    # 1. Primary key from environment or config
    primary = os.getenv("TELEPHONY_ENCRYPTION_KEY", "").strip()
    if not primary:
        try:
            from config import settings
            primary = getattr(settings, "telephony_encryption_key", "") or getattr(settings, "TELEPHONY_ENCRYPTION_KEY", "") or ""
            primary = str(primary).strip()
        except Exception:
            primary = ""
    if not primary:
        primary = os.getenv("AICALL_ENCRYPTION_KEY", "").strip()
    if primary:
        keys.append(primary)

    # 2. Additional / previous keys for rotation
    rotation_env = (
        os.getenv("TELEPHONY_ENCRYPTION_KEYS", "")
        or os.getenv("TELEPHONY_PREVIOUS_KEYS", "")
        or os.getenv("TELEPHONY_ROTATION_KEYS", "")
    )
    if not rotation_env:
        try:
            from config import settings
            rotation_env = getattr(settings, "telephony_encryption_keys", "") or ""
        except Exception:
            rotation_env = ""

    if rotation_env:
        for chunk in rotation_env.replace(";", ",").split(","):
            c = chunk.strip()
            if c and c not in keys:
                keys.append(c)

    # No repo-known fallback key: if nothing is configured, callers must fail
    # closed instead of silently encrypting under a key anyone with the repo has.
    return keys


def _derive_fernet_key(raw_key: str) -> bytes:
    """Derive a valid 32-byte urlsafe-base64 encoded key for Fernet from any key string."""
    k = (raw_key or "").strip()
    if not k:
        raise ValueError("empty encryption key")

    # Check if raw_key is already a valid 32-byte Fernet key (44 base64 chars)
    if len(k) == 44 and _HAS_CRYPTOGRAPHY:
        try:
            b = k.encode("ascii")
            Fernet(b)
            return b
        except Exception:
            pass

    digest = hashlib.sha256(k.encode("utf-8")).digest()
    return base64.urlsafe_b64encode(digest)


def _get_multi_fernet() -> Optional[MultiFernet]:
    """Build a MultiFernet instance from all active and rotated keys."""
    if not _HAS_CRYPTOGRAPHY:
        return None
    keys = _get_all_keys()
    fernet_instances: List[Fernet] = []
    for k in keys:
        try:
            f = Fernet(_derive_fernet_key(k))
            fernet_instances.append(f)
        except Exception as e:
            logger.warning("Failed to initialize Fernet key {}: {}", k[:6], e)
    if not fernet_instances:
        return None
    return MultiFernet(fernet_instances)


def _keystream(key: bytes, iv: bytes, length: int) -> bytes:
    """Generate pseudo-random keystream using HMAC-SHA256 in counter mode (pure-Python fallback)."""
    stream = bytearray()
    counter = 0
    while len(stream) < length:
        counter_bytes = counter.to_bytes(8, byteorder="big")
        block = hmac.new(key, iv + counter_bytes, hashlib.sha256).digest()
        stream.extend(block)
        counter += 1
    return bytes(stream[:length])


def _decrypt_stream_bundle(bundle: bytes, keys: List[str]) -> Optional[str]:
    """Attempt stream cipher decryption against multiple keys (legacy stream cipher backward compatibility)."""
    if len(bundle) < 16 + 16 + 32:
        return None
    salt = bundle[:16]
    iv = bundle[16:32]
    tag = bundle[-32:]
    encrypted_data = bundle[32:-32]
    payload_to_mac = salt + iv + encrypted_data

    for raw_k in keys:
        try:
            master_key = hashlib.sha256(raw_k.encode("utf-8")).digest()
            enc_key = hashlib.sha256(master_key + salt + b"enc").digest()
            mac_key = hashlib.sha256(master_key + salt + b"mac").digest()
            expected_tag = hmac.new(mac_key, payload_to_mac, hashlib.sha256).digest()
            if hmac.compare_digest(tag, expected_tag):
                ks = _keystream(enc_key, iv, len(encrypted_data))
                plaintext_bytes = bytes(a ^ b for a, b in zip(encrypted_data, ks))
                return plaintext_bytes.decode("utf-8")
        except Exception:
            continue
    return None


def is_encrypted(secret: Optional[str]) -> bool:
    """Check whether a secret string appears to be encrypted."""
    if not secret or not isinstance(secret, str):
        return False
    s = secret.strip()
    return s.startswith(_MAGIC_PREFIX) or (s.startswith("gAAAAA") and len(s) > 50)


def encrypt_secret(plaintext: Optional[str], *, force: bool = False) -> str:
    """Encrypt a sensitive secret string at rest using authenticated Fernet / AES encryption.

    If the text is already encrypted (starts with enc:v1:), returns it unchanged unless force=True.
    Empty or None values are returned as empty string.
    Format: enc:v1:<fernet_token>
    """
    if not plaintext:
        return ""
    plaintext_str = str(plaintext).strip()
    if not plaintext_str:
        return ""
    if not force and plaintext_str.startswith(_MAGIC_PREFIX):
        return plaintext_str

    if not _HAS_CRYPTOGRAPHY:
        raise RuntimeError(
            "The 'cryptography' package is required to encrypt secrets; "
            "the unreviewed pure-Python stream cipher was removed."
        )
    mf = _get_multi_fernet()
    if mf is None:
        raise RuntimeError(
            "No encryption key configured. Set TELEPHONY_ENCRYPTION_KEY or "
            "AICALL_ENCRYPTION_KEY; refusing to encrypt under a repo-known key."
        )
    token_bytes = mf.encrypt(plaintext_str.encode("utf-8"))
    return f"{_MAGIC_PREFIX}{token_bytes.decode('ascii')}"


def decrypt_secret(ciphertext: Optional[str]) -> str:
    """Decrypt a secret string encrypted by encrypt_secret.

    Supports:
    - Current primary key and all historical rotation keys.
    - Fernet AES authenticated tokens.
    - Legacy stream cipher bundles.
    - Unencrypted legacy plain text: returned as-is (backward-compatibility).

    If decryption fails or token is tampered with, returns empty string.
    """
    if not ciphertext:
        return ""
    cipher_str = str(ciphertext).strip()
    if not cipher_str:
        return ""

    # Backward-compatibility: unencrypted legacy rows are returned untouched
    if not is_encrypted(cipher_str):
        return cipher_str

    # Strip prefix if present
    token_str = cipher_str[len(_MAGIC_PREFIX):] if cipher_str.startswith(_MAGIC_PREFIX) else cipher_str

    if not _get_all_keys():
        logger.error(
            "Decryption requested but no encryption key is configured "
            "(TELEPHONY_ENCRYPTION_KEY / AICALL_ENCRYPTION_KEY)."
        )
        return ""

    # 1. Try Fernet MultiFernet across all configured keys
    mf = _get_multi_fernet()
    if mf is not None:
        try:
            decrypted_bytes = mf.decrypt(token_str.encode("ascii"))
            return decrypted_bytes.decode("utf-8")
        except InvalidToken:
            pass
        except Exception:
            pass

    # 2. Try legacy stream cipher bundle across all configured keys
    try:
        raw_bundle = base64.urlsafe_b64decode(token_str.encode("ascii"))
        keys = _get_all_keys()
        res = _decrypt_stream_bundle(raw_bundle, keys)
        if res is not None:
            return res
    except Exception:
        pass

    logger.warning("Decryption failed: signature mismatch or unknown key")
    return ""


def rotate_secret(ciphertext: Optional[str]) -> str:
    """Re-encrypt an existing secret (or legacy plain text) under the current primary encryption key.

    If the secret cannot be decrypted, returns the original ciphertext.
    """
    if not ciphertext:
        return ""
    plain = decrypt_secret(ciphertext)
    if not plain:
        return str(ciphertext)
    return encrypt_secret(plain, force=True)


def encryption_key_configured() -> bool:
    """True when at least one real (env/config) encryption key is set."""
    return bool(_get_all_keys())


def require_encryption_key() -> None:
    """Fail fast at startup when no encryption key is configured."""
    if not encryption_key_configured():
        raise RuntimeError(
            "No encryption key configured. Set TELEPHONY_ENCRYPTION_KEY or "
            "AICALL_ENCRYPTION_KEY before storing or reading secrets."
        )


def mask_secret(secret: Optional[str], prefix_len: int = 4, suffix_len: int = 4) -> str:
    """Mask a sensitive credential for display in UI or logs.

    Example: 'vobiz_secret_token_123456789' -> 'vobi••••••••6789'.
    If encrypted, decrypts first before masking.
    Credentials are never exposed in plain text.
    """
    if not secret:
        return ""
    raw = decrypt_secret(secret)
    if not raw:
        return ""
    n = len(raw)
    if n <= (prefix_len + suffix_len):
        return "•" * n
    return raw[:prefix_len] + "•" * max(4, n - prefix_len - suffix_len) + raw[-suffix_len:]

