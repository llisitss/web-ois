"""Гонка за аудиторию: три запроса одновременно создают мероприятия в одной аудитории
на одно и то же время (BR-1: аудитория не может быть занята дважды).

Запуск при работающем API:

    python api/scripts/race_rooms.py

Адрес API — переменная окружения API_URL (по умолчанию http://localhost:8000).
Число одновременных запросов — первый аргумент. Аудитория — второй аргумент.

    python api/scripts/race_rooms.py 6 3
"""
import os
import random
import sys
import threading
from collections import Counter
from datetime import datetime, timedelta, timezone
from json import dumps, loads
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

API_URL = os.environ.get("API_URL", "http://localhost:8000")
REQUESTS = int(sys.argv[1]) if len(sys.argv) > 1 else 3
ROOM_ID = int(sys.argv[2]) if len(sys.argv) > 2 else 3

TOMSK = timezone(timedelta(hours=7))


def random_slot() -> tuple[datetime, datetime]:
    """Свободное окно на два часа: случайное, чтобы повторные запуски не упирались
    в мероприятия, созданные прошлым запуском."""
    day = datetime(2027, 1, 1, tzinfo=TOMSK) + timedelta(days=random.randint(0, 300))
    start = day.replace(hour=random.randint(9, 20), microsecond=0)
    return start, start + timedelta(hours=2)


def create(starts_at: datetime, ends_at: datetime, index: int, barrier: threading.Barrier) -> tuple[int, str]:
    payload = {
        "title": f"Гонка за аудиторию #{index}",
        "description": "Одновременная попытка занять одно и то же время",
        "club_id": 1,
        "room_id": ROOM_ID,
        "starts_at": starts_at.isoformat(),
        "ends_at": ends_at.isoformat(),
        "capacity": 20,
    }
    request = Request(
        f"{API_URL}/api/events",
        data=dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    barrier.wait()
    try:
        with urlopen(request, timeout=15) as response:
            return response.status, response.read().decode("utf-8")
    except HTTPError as exc:
        return exc.code, exc.read().decode("utf-8")
    except URLError as exc:
        return 0, f"Запрос не дошёл: {exc.reason}"


def main() -> None:
    starts_at, ends_at = random_slot()
    print(f"Аудитория {ROOM_ID}, {starts_at:%d.%m.%Y %H:%M}–{ends_at:%H:%M}, запросов: {REQUESTS}")

    barrier = threading.Barrier(REQUESTS)
    threads = []
    results = [None] * REQUESTS
    for i in range(REQUESTS):
        def run(i=i):
            results[i] = create(starts_at, ends_at, i, barrier)
        threads.append(threading.Thread(target=run))
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    codes = Counter()
    texts = Counter()
    for index, (code, body) in enumerate(results, start=1):
        detail = loads(body).get("detail", body) if body else ""
        codes[code] += 1
        texts[(code, detail)] += 1
        print(f"{index}. {code} {detail}")

    print(f"\nКоды: {dict(sorted(codes.items()))}")
    print("Тексты ошибок:")
    for (code, detail), count in texts.most_common():
        print(f"  {code} x{count}: {detail}")
    print("Создано мероприятий:", codes[201])


if __name__ == "__main__":
    main()