from celery import Celery
from kombu import Queue, Exchange

# Initialize Celery app
app = Celery('mercury_crm')

# Broker and Backend (using Redis primarily)
app.conf.broker_url = 'redis://localhost:6379/0'
app.conf.result_backend = 'redis://localhost:6379/1'

# Task Serialization
app.conf.task_serializer = 'json'
app.conf.result_serializer = 'json'
app.conf.accept_content = ['json']

# Timezone
app.conf.timezone = 'UTC'

# Specialized Queues
app.conf.task_queues = (
    Queue('high_priority', Exchange('high_priority'), routing_key='high.#'),
    Queue('normal', Exchange('normal'), routing_key='normal.#'),
    Queue('low_priority', Exchange('low_priority'), routing_key='low.#'),
    Queue('night_shift', Exchange('night_shift'), routing_key='night.#'),
)

# Default Queue
app.conf.task_default_queue = 'normal'
app.conf.task_default_exchange = 'normal'
app.conf.task_default_routing_key = 'normal.default'

# Task Routes (Example mapping)
app.conf.task_routes = {
    'tasks.send_urgent_reply': {'queue': 'high_priority', 'routing_key': 'high.urgent'},
    'tasks.bulk_campaign': {'queue': 'normal', 'routing_key': 'normal.bulk'},
    'tasks.account_warmup': {'queue': 'low_priority', 'routing_key': 'low.warmup'},
    'tasks.night_maintenance': {'queue': 'night_shift', 'routing_key': 'night.maint'},
}

# Worker Settings
# Prefetch multiplier 1 ensures tasks are distributed fairly and not hogged
app.conf.worker_prefetch_multiplier = 1

# Rate Limits (can be set per task, but global default here)
app.conf.task_annotations = {
    'tasks.account_warmup': {'rate_limit': '10/m'}
}
