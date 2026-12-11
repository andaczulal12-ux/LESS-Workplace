from threading import RLock
from contextlib import contextmanager

active_requests = {}
request_lock = RLock()


def begin_request(workspace_id):

    with request_lock:
        active_requests[workspace_id] = (
            active_requests.get(workspace_id, 0) + 1
        )


def end_request(workspace_id):

    with request_lock:

        remaining = active_requests.get(
            workspace_id, 0
        ) - 1

        if remaining <= 0:
            active_requests.pop(workspace_id, None)
        else:
            active_requests[workspace_id] = remaining


def has_active_requests(workspace_id):

    with request_lock:
        return active_requests.get(workspace_id, 0) > 0


@contextmanager
def cleanup_guard(workspace_id):

    with request_lock:
        yield not has_active_requests(workspace_id)
