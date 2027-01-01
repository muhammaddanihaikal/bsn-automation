"""Helper untuk menghasilkan kode 6 digit Authenticator (TOTP)."""

import time

import pyotp


def get_totp(secret: str, min_remaining_seconds: int = 5) -> str:
    """Hasilkan kode TOTP 6 digit yang aman dari batas kedaluwarsa 30 detik."""
    cleaned_secret = secret.strip().replace(" ", "")
    if not cleaned_secret:
        raise ValueError(
            "INTERNAL_SUPERADMIN_TOTP_SECRET belum diisi di .env atau environment"
        )

    totp = pyotp.TOTP(cleaned_secret)

    # Tunggu jendela 30 detik baru agar kode tidak kedaluwarsa saat disubmit
    remaining = totp.interval - (time.time() % totp.interval)
    if remaining < min_remaining_seconds:
        time.sleep(remaining + 0.5)

    return totp.now()
