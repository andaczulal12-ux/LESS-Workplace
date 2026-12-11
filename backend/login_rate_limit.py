import time

from collections import deque
from threading import Lock

from fastapi import HTTPException

from backend.demo_security import is_demo_mode


MAX_ATTEMPTS = 5
GLOBAL_MAX_ATTEMPTS = 30
WINDOW_SECONDS = 60

attempts = {}
global_attempts = deque()

lock = Lock()


def check_login_rate_limit(client_ip):

    if not is_demo_mode():
        return

    now = time.monotonic()
    cutoff = now - WINDOW_SECONDS

    with lock:

        for key in list(attempts):

            queue = attempts[key]

            while queue and queue[0] <= cutoff:
                queue.popleft()

            if not queue:
                del attempts[key]

        while global_attempts and global_attempts[0] <= cutoff:
            global_attempts.popleft()

        if len(global_attempts) >= GLOBAL_MAX_ATTEMPTS:
            raise HTTPException(
                status_code=429,
                detail="Too many login requests. Try again later.",
                headers={"Retry-After": "60"}
            )

        queue = attempts.setdefault(client_ip, deque())

        if len(queue) >= MAX_ATTEMPTS:
            raise HTTPException(
                status_code=429,
                detail="Too many login attempts. Try again later.",
                headers={"Retry-After": "60"}
            )

        queue.append(now)
        global_attempts.append(now)
