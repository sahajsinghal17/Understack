import argparse

from rq import SpawnWorker
from rq.serializers import JSONSerializer

from app.core.config import Settings
from app.core.infrastructure import make_redis, resolve_connection_urls
from app.jobs.queue import make_queue


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Understack foundation queue worker.")
    parser.add_argument("--burst", action="store_true", help="Exit when the queue is empty.")
    args = parser.parse_args()

    url = resolve_connection_urls(Settings()).redis
    if url is None:
        raise SystemExit("Redis configuration is missing.")
    connection = make_redis(url, worker=True)
    try:
        worker = SpawnWorker(
            [make_queue(connection)], connection=connection, serializer=JSONSerializer
        )
        worker.work(burst=args.burst)
    finally:
        connection.close()


if __name__ == "__main__":
    main()
