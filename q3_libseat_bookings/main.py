#LibSeat booking spike: v1 (confirm inside request) vs v2 (confirm on a queue)
import queue
import threading
import time
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()

CONFIRM_TIME = 0.3          # slow confirmation step (seconds)
seats = {}                  # seat_id -> student_id
lock = threading.Lock()
jobs = queue.Queue()
confirmed = {"v1": 0, "v2": 0}


class Booking(BaseModel):
    student_id: str
    seat_id: int


def reserve(booking: Booking):
    # a seat must never be given to two students
    with lock:
        if booking.seat_id in seats:
            raise HTTPException(status_code=409, detail="Seat already booked")
        seats[booking.seat_id] = booking.student_id


def confirm(booking: Booking):
    time.sleep(CONFIRM_TIME)   # e.g. email / payment / audit step


@app.post("/v1/bookings")
def book_v1(booking: Booking):
    reserve(booking)
    confirm(booking)
    confirmed["v1"] += 1
    return {"status": "confirmed", "seat_id": booking.seat_id}


@app.post("/v2/bookings")
def book_v2(booking: Booking):
    reserve(booking)
    jobs.put((booking, time.time()))
    return {"status": "received", "seat_id": booking.seat_id}


def worker():
    while True:
        booking, queued_at = jobs.get()
        confirm(booking)
        confirmed["v2"] += 1
        stats["last_delay"] = round(time.time() - queued_at, 2)


stats = {"last_delay": 0.0}
threading.Thread(target=worker, daemon=True).start()


@app.get("/stats")
def get_stats():
    return {"seats_booked": len(seats), "confirmed": confirmed,
            "queue_waiting": jobs.qsize(), "last_confirm_delay_s": stats["last_delay"]}


@app.post("/reset")
def reset():
    with lock:
        seats.clear()
    return {"status": "reset"}
