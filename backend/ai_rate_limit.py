from collections import defaultdict, deque
from threading import Lock
from time import monotonic

from fastapi import HTTPException

from backend.demo_security import is_demo_mode


USER_LIMIT = 5
GLOBAL_LIMIT = 15
DAILY_LIMIT = 100

MINUTE = 60
DAY = 86400

user_requests = defaultdict(deque)
global_requests = deque()
daily_requests = deque()

rate_lock = Lock()


def remove_expired(queue, now, period):
    while queue and now - queue[0] >= period:
        queue.popleft()


def check_ai_rate_limit(user_id: int, cost: int = 1):

    if not is_demo_mode():
        return

    now = monotonic()

    with rate_lock:

        user_queue = user_requests[user_id]

        remove_expired(user_queue, now, MINUTE)
        remove_expired(global_requests, now, MINUTE)
        remove_expired(daily_requests, now, DAY)

        if (
            len(user_queue) + cost > USER_LIMIT
            or len(global_requests) + cost > GLOBAL_LIMIT
            or len(daily_requests) + cost > DAILY_LIMIT
        ):
            raise HTTPException(
                status_code=429,
                detail=(
                    "Demo AI usage limit reached. "
                    "Please try again later."
                )
            )

        for _ in range(cost):
            user_queue.append(now)
            global_requests.append(now)
            daily_requests.append(now)
