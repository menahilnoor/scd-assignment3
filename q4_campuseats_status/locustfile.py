#Locust load test for CampusEats order status
# Choose the variant with an environment variable: VARIANT=poll or VARIANT=sse
# "staleness" = time between the status changing on the server and the phone seeing it
import json
import os
import random
import time
from locust import HttpUser, task, constant, between

VARIANT = os.getenv("VARIANT", "poll")


def report_staleness(user, changed_at):
    staleness_ms = (time.time() - changed_at) * 1000
    user.environment.events.request.fire(request_type="STALENESS", name=VARIANT,
                                         response_time=staleness_ms, response_length=0,
                                         exception=None, context={})


class PollingStudent(HttpUser):
    wait_time = constant(2)          # the app polls every 2 seconds

    def on_start(self):
        self.order_id = random.randint(1, 50)
        self.last_seen = None

    @task
    def poll(self):
        r = self.client.get(f"/status/{self.order_id}", name="/status")
        data = r.json()
        if data["changed_at"] != self.last_seen:
            if self.last_seen is not None:
                report_staleness(self, data["changed_at"])
            self.last_seen = data["changed_at"]


class SSEStudent(HttpUser):
    wait_time = between(1, 3)        # after the screen closes, the student reopens it a bit later

    @task
    def listen(self):
        order_id = random.randint(1, 50)
        start = time.time()
        first = True
        with self.client.get(f"/stream/{order_id}", name="/stream", stream=True,
                             catch_response=True) as r:
            r.success()
            for line in r.iter_lines():
                if line.startswith(b"data:"):
                    data = json.loads(line[5:])
                    if not first:       # the first event is the current status, not a change
                        report_staleness(self, data["changed_at"])
                    first = False
                if time.time() - start > 15:   # the student keeps the status screen open for ~15 s
                    break


# only run the class for the chosen variant
if VARIANT == "poll":
    SSEStudent.abstract = True
else:
    PollingStudent.abstract = True
