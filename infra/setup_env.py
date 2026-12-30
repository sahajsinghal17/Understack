"""Create local infrastructure configuration once, without printing credentials."""

import os
import secrets
from pathlib import Path

DIRECTORY = Path(__file__).resolve().parent


def main() -> None:
    target = DIRECTORY / ".env"
    template = (DIRECTORY / ".env.example").read_text()
    content = template.replace("POSTGRES_PASSWORD=\n", f"POSTGRES_PASSWORD={secrets.token_hex(24)}\n")
    try:
        descriptor = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        print("infra/.env already exists; preserved.")
        return
    with os.fdopen(descriptor, "w") as output:
        output.write(content)
    print("Created infra/.env with a generated local PostgreSQL password.")


if __name__ == "__main__":
    main()
