import math
from datetime import timedelta

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import LoginAttempt

MAX_ATTEMPTS = 5
WINDOW = timedelta(minutes=15)


def normalize_email(email: str) -> str:
    return email.strip().lower()


def minutes_left(session: Session, email: str) -> int | None:
    """None — попытку ещё можно сделать, иначе — минуты до конца окна."""
    failed, oldest, now = session.execute(
        select(func.count(), func.min(LoginAttempt.attempted_at), func.now())
        .where(LoginAttempt.email == email, LoginAttempt.attempted_at >= func.now() - WINDOW)
    ).one()
    if failed < MAX_ATTEMPTS:
        return None
    return max(1, math.ceil((oldest + WINDOW - now).total_seconds() / 60))


def too_many_error(minutes: int) -> HTTPException:
    return HTTPException(
        status.HTTP_429_TOO_MANY_REQUESTS,
        f"Слишком много попыток, попробуйте через {minutes} минут",
    )


def record_failure(session: Session, email: str) -> None:
    session.add(LoginAttempt(email=email))