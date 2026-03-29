# project_name/celery.py
from __future__ import absolute_import, unicode_literals
import os
from celery import Celery
from django.conf import settings
from celery.schedules import crontab
from celery.result import AsyncResult

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'custompro.settings')

# Create an instance of the Celery class
app = Celery('orderapp', backend='redis://localhost:6379/0', broker='redis://localhost:6379/0')

# app.conf.update(
#     broker_url='redis://127.0.0.1:6379/0',  
#     broker_connection_retry_on_startup=True,  
    
# )
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks(lambda: settings.INSTALLED_APPS)
app.conf.beat_schedule = {
    'send_promotional_email_every_monday': {
        'task': 'orderapp.task.send_promotional_email',
        'schedule': crontab(minute='*/5'),  
    },
}

@app.task(bind=True)
def debug_task(self):
    print(f'Request: {self.request!r}')
