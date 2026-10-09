def echo_validator(text: str) -> bool:
    letters = [c.lower() for c in text if c.isalpha()]
    return bool(letters) and letters == letters[::-1]
