#Locust load test for LibSeat bookings
# Choose the variant with an environment variable: VARIANT=v1 or VARIANT=v2
import itertools
import os
from locust import HttpUser, task, between

VARIANT = os.getenv("VARIANT", "v1")
seat_counter = itertools.count(1)   # every request asks for a new seat


class Student(HttpUser):
    # a student taps "Book" and then takes 1-3 s before the next action
    wait_time = between(1, 3)

    @task
    def book_seat(self):
        seat = next(seat_counter)
        self.client.post(f"/{VARIANT}/bookings",
                         json={"student_id": f"S{seat}", "seat_id": seat},
                         name=f"/{VARIANT}/bookings")
