import asyncio
import tempfile
import unittest
from pathlib import Path

from events import EventManager


class EventManagerTests(unittest.TestCase):
    def test_records_persist_and_can_be_filtered(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = Path(directory) / "events.db"
            manager = EventManager(db_path)

            first = manager.record(
                "p1",
                "file.indexed",
                {"path": "src/main.py", "chunks": 2}
            )
            manager.record(
                "p2",
                "ask.completed",
                {"session_id": "session-1", "retrieved_chunks": 1}
            )

            reopened = EventManager(db_path)
            p1_events = reopened.get_events(source="p1")
            later_events = reopened.get_events(after_id=first["id"])

        self.assertEqual(len(p1_events), 1)
        self.assertEqual(p1_events[0]["data"]["chunks"], 2)
        self.assertEqual([item["event"] for item in later_events], ["ask.completed"])

    def test_record_notifies_live_async_subscribers(self):
        async def receive_event():
            with tempfile.TemporaryDirectory() as directory:
                manager = EventManager(Path(directory) / "events.db")
                queue = await manager.subscribe()
                try:
                    await asyncio.to_thread(
                        manager.record,
                        "p3",
                        "patch.started",
                        {"attempts": 3}
                    )
                    message = await asyncio.wait_for(queue.get(), timeout=1)
                finally:
                    manager.unsubscribe(queue)
                return message

        message = asyncio.run(receive_event())
        self.assertEqual(message["source"], "p3")
        self.assertEqual(message["event"], "patch.started")
        self.assertEqual(message["data"]["attempts"], 3)

    def test_concurrent_events_reach_subscriber_in_id_order(self):
        async def receive_events():
            with tempfile.TemporaryDirectory() as directory:
                manager = EventManager(Path(directory) / "events.db")
                queue = await manager.subscribe()
                try:
                    await asyncio.gather(*[
                        asyncio.to_thread(
                            manager.record,
                            "p1",
                            "file.indexed",
                            {"path": f"file-{index}.py"}
                        )
                        for index in range(12)
                    ])
                    return [
                        (await asyncio.wait_for(queue.get(), timeout=1))["id"]
                        for _ in range(12)
                    ]
                finally:
                    manager.unsubscribe(queue)

        event_ids = asyncio.run(receive_events())
        self.assertEqual(event_ids, sorted(event_ids))

    def test_rejects_invalid_limits(self):
        with tempfile.TemporaryDirectory() as directory:
            manager = EventManager(Path(directory) / "events.db")
            with self.assertRaises(ValueError):
                manager.get_events(limit=0)


if __name__ == "__main__":
    unittest.main()
