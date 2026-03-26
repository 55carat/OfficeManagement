import re


def is_valid_email(email: str) -> bool:
    return bool(re.match(r"^[\w.+-]+@[\w-]+\.[a-zA-Z]{2,}$", email.strip()))


def is_valid_phone(phone: str) -> bool:
    return bool(re.match(r"^[6-9]\d{9}$", phone.strip()))


def is_valid_aadhar(aadhar: str) -> bool:
    digits = re.sub(r"\s", "", aadhar.strip())
    return digits.isdigit() and len(digits) == 12


def is_valid_ifsc(ifsc: str) -> bool:
    return bool(re.match(r"^[A-Z]{4}0[A-Z0-9]{6}$", ifsc.strip().upper()))


def is_valid_password(password: str) -> tuple[bool, str]:
    """Returns (valid, reason). Password must be 8+ chars."""
    if len(password) < 8:
        return False, "Password must be at least 8 characters"
    return True, ""
