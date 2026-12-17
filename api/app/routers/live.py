import asyncio
from collections.abc import AsyncIterable

import psycopg
from fastapi import APIRouter, Request
from fastapi.sse import EventSourceResponse, ServerSentEvent
from starlette.concurrency import run_in_threadpool

from app.db import SessionLocal
from app.live import HEARTBEAT, Subscription, hub, seats_snapshot, viewers_hub

router = APIRouter(prefix="/api/live", tags=["Реальное время"])

def load_snapshot() -> list[dict]:
    with SessionLocal() as session:
        return seats_snapshot(session)

@router.get("/seats", response_class=EventSourceResponse, summary="Поток свободных мест")
async def seats_stream() -> AsyncIterable[ServerSentEvent]:
    subscription = hub.subscribe()
    try:
        snapshot = await run_in_threadpool(load_snapshot)
        yield ServerSentEvent(event="snapshot", data=snapshot, retry=3000)
        while not (subscription.dropped and subscription.queue.empty()):
            payload = await subscription.queue.get()
            yield ServerSentEvent(event="seats", raw_data=payload)
    finally:
        hub.unsubscribe(subscription)

@router.get(
    "/events/{event_id}/viewers",
    response_class=EventSourceResponse,
    summary="Счётчик зрителей мероприятия",
)
async def viewers_stream(event_id: int, request: Request) -> AsyncIterable[ServerSentEvent]:
    subscription = Subscription()
    viewers_hub.join(event_id, subscription)
    try:
        while not (subscription.dropped and subscription.queue.empty()):
            try:
                payload = await asyncio.wait_for(subscription.queue.get(), HEARTBEAT)
            except TimeoutError:
                if await request.is_disconnected():
                    break
                payload = viewers_hub.payload(event_id)
            yield ServerSentEvent(event="viewers", raw_data=payload)
    finally:
        viewers_hub.leave(event_id, subscription)