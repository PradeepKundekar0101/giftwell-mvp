"""Create or promote an admin user.

Usage:
    python -m app.scripts.create_admin <email> <password> [name]
"""

import asyncio
import sys

from sqlalchemy import select

from app.core.security import hash_password
from app.db.models import User
from app.db.session import SessionLocal


async def create_admin(email: str, password: str, name: str = "Admin") -> str:
    async with SessionLocal() as db:
        user = (
            await db.execute(select(User).where(User.email == email))
        ).scalar_one_or_none()
        if user:
            user.is_admin = True
            if password:
                user.password_hash = hash_password(password)
            action = "promoted existing user"
        else:
            user = User(
                email=email,
                password_hash=hash_password(password),
                name=name,
                is_admin=True,
            )
            db.add(user)
            action = "created admin"
        await db.commit()
    return action


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python -m app.scripts.create_admin <email> <password> [name]")
        raise SystemExit(1)
    email, password = sys.argv[1], sys.argv[2]
    name = sys.argv[3] if len(sys.argv) > 3 else "Admin"
    result = asyncio.run(create_admin(email, password, name))
    print(f"{result}: {email} (is_admin=True)")
