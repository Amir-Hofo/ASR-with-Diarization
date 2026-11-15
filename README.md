### Running the Program

1. Start RabbitMQ and Redis:

```bash
docker run -d --rm -p 5672:5672 -p 15672:15672 --name rabbitmq_local rabbitmq:3-management
```

```bash
docker run -d --rm -p 6379:6379 --name redis_local redis:alpine
```

2. Start the Celery worker:

```bash
celery -A task_queue.worker.celery_app worker --loglevel=info --concurrency=2
```

3. In a separate terminal, submit audio files for processing:

```bash
python main.py
```

4. Stop RabbitMQ and Redis containers:

```bash
docker stop rabbitmq_local redis_local
```