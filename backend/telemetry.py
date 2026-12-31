"""Ephemeral, process-local API metrics, deliberately excluding request bodies and secrets."""
from collections import defaultdict
from threading import Lock


class RequestMetrics:
    def __init__(self):
        self._lock = Lock()
        self._rows = defaultdict(lambda: {'requests': 0, 'errors': 0, 'duration_ms_sum': 0.0})

    def record(self, route: str, method: str, status: int, elapsed_ms: float) -> None:
        key = f'{method} {route}'
        with self._lock:
            row = self._rows[key]
            row['requests'] += 1
            row['errors'] += int(status >= 500)
            row['duration_ms_sum'] += max(0, elapsed_ms)

    def snapshot(self) -> dict:
        with self._lock:
            return {'scope': 'single_process_demo', 'routes': [
                {'route': route, 'requests': row['requests'], 'server_errors': row['errors'],
                 'average_duration_ms': round(row['duration_ms_sum'] / row['requests'], 2)}
                for route, row in sorted(self._rows.items())
            ]}
