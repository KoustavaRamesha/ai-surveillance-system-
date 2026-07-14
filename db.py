import queue
import threading
import time
from pymongo import MongoClient
import config

class DatabaseWriter:
    def __init__(self):
        self.queue = queue.Queue()
        self.db_enabled = False
        self.mongo_client = None
        self.collection = None
        self.consecutive_failures = 0
        self.failure_threshold = 5
        self.circuit_tripped = False
        self.last_retry_time = 0
        self.retry_cooldown = 30  # seconds before attempting reconnection
        self.worker_thread = None
        self.running = False

    def connect(self):
        try:
            self.mongo_client = MongoClient(config.MONGO_URI, serverSelectionTimeoutMS=2000)
            self.mongo_client.admin.command("ping")
            db = self.mongo_client[config.DB_NAME]
            self.collection = db["incidents"]
            self.db_enabled = True
            self.consecutive_failures = 0
            self.circuit_tripped = False
            print("Connected to MongoDB successfully.")
        except Exception as e:
            print(f"Warning: Could not connect to MongoDB: {e}")
            print("Pipeline will run in DATABASE-LESS mode (alerts printed to terminal only).")
            self.db_enabled = False

    def start(self):
        self.running = True
        self.connect()
        self.worker_thread = threading.Thread(target=self._worker, daemon=True)
        self.worker_thread.start()

    def stop(self):
        self.running = False
        # Put sentinel to stop worker
        self.queue.put(None)
        if self.worker_thread:
            self.worker_thread.join(timeout=2.0)
        if self.mongo_client:
            self.mongo_client.close()

    def enqueue_incident(self, incident):
        if not self.db_enabled:
            return
        self.queue.put(incident)

    def _worker(self):
        while self.running:
            try:
                incident = self.queue.get(timeout=1.0)
                if incident is None:
                    break
                
                self._write_to_db(incident)
                self.queue.task_done()
            except queue.Empty:
                continue

    def _write_to_db(self, incident):
        now = time.time()
        if self.circuit_tripped:
            if now - self.last_retry_time > self.retry_cooldown:
                print("[Database] Circuit breaker cooling down, attempting connection check...")
                try:
                    self.mongo_client.admin.command("ping")
                    self.circuit_tripped = False
                    self.consecutive_failures = 0
                    print("[Database] Circuit breaker reset. Re-established connection.")
                except Exception:
                    self.last_retry_time = now
                    print("[Database] MongoDB connection check failed. Discarding incident write to prevent lag.")
                    return
            else:
                return

        try:
            # Ensure safe insert
            if self.collection is not None:
                self.collection.insert_one(incident)
                self.consecutive_failures = 0
        except Exception as e:
            self.consecutive_failures += 1
            print(f"[Database Error] Failed to write incident: {e}")
            if self.consecutive_failures >= self.failure_threshold:
                self.circuit_tripped = True
                self.last_retry_time = now
                print(f"[Database Warning] Circuit breaker tripped after {self.consecutive_failures} consecutive failures. Disabling writes for {self.retry_cooldown} seconds.")
