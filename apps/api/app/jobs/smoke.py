from time import monotonic, sleep

from rq.job import JobStatus

from app.core.config import Settings
from app.core.infrastructure import make_redis, resolve_connection_urls
from app.jobs.queue import make_queue
from app.jobs.tasks import infrastructure_smoke


def main() -> None:
    url = resolve_connection_urls(Settings()).redis
    if url is None:
        raise SystemExit("Redis configuration is missing.")
    connection = make_redis(url)
    try:
        job = make_queue(connection).enqueue(
            infrastructure_smoke,
            job_timeout=15,
            ttl=60,
            result_ttl=60,
            failure_ttl=60,
        )
        print(f"Queued job {job.id}; waiting for a separate worker.", flush=True)
        deadline = monotonic() + 25
        while monotonic() < deadline:
            status = job.get_status(refresh=True)
            if status == JobStatus.FINISHED:
                if job.return_value() != {"status": "ok", "task": "infrastructure_smoke"}:
                    raise SystemExit("Unexpected smoke job result.")
                print("RQ smoke job finished successfully.")
                return
            if status in {JobStatus.FAILED, JobStatus.STOPPED, JobStatus.CANCELED}:
                raise SystemExit(f"Smoke job ended with status: {status}.")
            sleep(0.25)
        raise SystemExit("Smoke job timed out; check that the foundation worker is running.")
    finally:
        connection.close()


if __name__ == "__main__":
    main()
