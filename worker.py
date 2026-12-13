from redis import Redis
from rq import SimpleWorker

from app.config import get_redis_url


def main() -> None:
    connection = Redis.from_url(get_redis_url())
    SimpleWorker(["training"], connection=connection).work(with_scheduler=True)


if __name__ == "__main__":
    main()

