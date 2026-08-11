import secrets
import string

# Characters used for short-code generation (alphanumeric only, 62 possible characters).
ALPHABET = string.ascii_letters + string.digits
CODE_LENGTH = 7


def generate_short_code(length: int = CODE_LENGTH) -> str:
    """Generate a cryptographically random alphanumeric short code.

    Why secrets instead of random?
    `random.choice` is predictable if the seed is known. By using `secrets.choice`, 
    we ensure the generated codes cannot be easily guessed or sequentially predicted, 
    making the shortened URLs more secure.
    """
    return "".join(secrets.choice(ALPHABET) for _ in range(length))

