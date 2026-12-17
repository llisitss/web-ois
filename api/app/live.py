import asyncio
import json
import logging
from dataclasses import dataclass, field

import psycopg
from sqlalchemy import select, func, make_url
from sqlalchemy.orm import Session

from app.db import DATABASE_URL
from app.models import FREE_SEATS, Event

CHANNEL = "seats"
HEARTBEAT = 3
logger = logging.getLogger("app.live")

LISTEN_DSN = make_url(DATABASE_URL).set(drivername="postgresql").render_as_string(hide_password=False)


def seats_snapshot(session: Session) -> list[dict]:
    rows = session.execute(
        select(Event.id, FREE_SEATS, Event.status).where(
            Event.status == "published", Event.starts_at > func.now()
        )
    ).all()
    return [{"event_id": event_id, "free_seats": free, "status": status} for event_id, free, status in rows]


@dataclass(eq=False)
class Subscription:
    queue: asyncio.Queue[str] = field(default_factory=lambda: asyncio.Queue(maxsize=100))
    dropped: bool = False


def deliver(subscription: Subscription, payload: str) -> None:
    try:
        subscription.queue.put_nowait(payload)
    except asyncio.QueueFull:
        subscription.dropped = True


class SeatsHub:

    def __init__(self) -> None:
        self._subscriptions: set[Subscription] = set()

    @property
    def size(self) -> int:
        return len(self._subscriptions)

    def subscribe(self) -> Subscription:
        subscription = Subscription()
        self._subscriptions.add(subscription)
        return subscription

    def unsubscribe(self, subscription: Subscription) -> None:
        self._subscriptions.discard(subscription)

    def publish(self, payload: str) -> None:
        for subscription in list(self._subscriptions):
            deliver(subscription, payload)
            if subscription.dropped:
                self._subscriptions.discard(subscription)

    async def listen(self) -> None:
        """Одно соединение LISTEN на весь процесс. Оборвалось — через 2 секунды заново."""
        while True:
            try:
                async with await psycopg.AsyncConnection.connect(LISTEN_DSN, autocommit=True) as conn:
                    await conn.execute(f"LISTEN {CHANNEL}")
                    logger.info("live: слушаю канал %s", CHANNEL)
                    async for notify in conn.notifies():
                        self.publish(notify.payload)
            except psycopg.OperationalError as exc:
                logger.warning("live: нет соединения с базой (%s), повтор через 2 с", exc)
                await asyncio.sleep(2)


class ViewersHub:

    def __init__(self) -> None:
        self._viewers: dict[int, set[Subscription]] = {}

    def count(self, event_id: int) -> int:
        return len(self._viewers.get(event_id, set()))

    def payload(self, event_id: int) -> str:
        return json.dumps({"event_id": event_id, "viewers": self.count(event_id)})

    def join(self, event_id: int, subscription: Subscription) -> None:
        self._viewers.setdefault(event_id, set()).add(subscription)
        self.publish(event_id)

    def leave(self, event_id: int, subscription: Subscription) -> None:
        viewers = self._viewers.get(event_id)
        if viewers is None:
            return
        viewers.discard(subscription)
        if viewers:
            self.publish(event_id)
        else:
            del self._viewers[event_id]

    def publish(self, event_id: int) -> None:
        viewers = self._viewers.get(event_id)
        if not viewers:
            return
        payload = self.payload(event_id)
        for subscription in list(viewers):
            deliver(subscription, payload)
            if subscription.dropped:
                viewers.discard(subscription)


hub = SeatsHub()
viewers_hub = ViewersHub()