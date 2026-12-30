from redis import Redis
from rq import Queue
from rq.serializers import JSONSerializer

# Foundation-only smoke queue. Domain queues and persistent jobs arrive in M3/M9.
FOUNDATION_QUEUE = "understack:foundation"


def make_queue(connection: Redis) -> Queue:
    return Queue(FOUNDATION_QUEUE, connection=connection, serializer=JSONSerializer)
