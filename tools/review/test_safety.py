"""Guard checks: no live service or database is modified by these tests."""

import importlib.util
import io
import json
import socket
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("review", Path(__file__).with_name("review.py"))
review = importlib.util.module_from_spec(spec)
spec.loader.exec_module(review)


class ReviewSafetyTests(unittest.TestCase):
    def test_available_rejects_an_existing_listener(self):
        with socket.socket() as listener:
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            listener.bind(("127.0.0.1", 0))
            listener.listen(1)
            with self.assertRaisesRegex(RuntimeError, "occupied"):
                review.available(listener.getsockname()[1])

    def test_available_accepts_a_closed_server_in_time_wait(self):
        with socket.socket() as listener:
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            listener.bind(("127.0.0.1", 0))
            port = listener.getsockname()[1]
            listener.listen(1)
            with socket.create_connection(("127.0.0.1", port)) as client:
                connection, _ = listener.accept()
                connection.close()
                self.assertEqual(client.recv(1), b"")
        review.available(port)

    def test_reset_requires_interactive_confirmation_before_any_service_change(self):
        with patch.object(review.sys, "stdin", io.StringIO("RESET morix_review_v1\n")):
            with patch.object(review, "stop") as stop:
                with self.assertRaisesRegex(RuntimeError, "interactive terminal"):
                    review.reset({})
                stop.assert_not_called()

    def test_wrong_reset_phrase_preserves_services_and_records(self):
        terminal = io.StringIO()
        terminal.isatty = lambda: True
        with patch.object(review.sys, "stdin", terminal):
            with patch("builtins.input", return_value="reset"):
                with patch.object(review, "stop") as stop:
                    review.reset({})
                    stop.assert_not_called()

    def test_unknown_state_directory_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            (state / "existing-data").write_text("preserve me")
            with patch.object(review, "STATE", state):
                with self.assertRaisesRegex(RuntimeError, "Unrecognized review directory"):
                    review.configuration()
            self.assertEqual((state / "existing-data").read_text(), "preserve me")

    def test_foreign_ownership_marker_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            (state / "config.json").write_text(json.dumps({"marker": "another-project"}))
            with patch.object(review, "STATE", state):
                with self.assertRaisesRegex(RuntimeError, "ownership marker"):
                    review.configuration()

    def test_recycled_pid_is_not_signaled(self):
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            record = {"pid": 1234, "identity": "old", **review.namespace_record()}
            (state / "backend.pid.json").write_text(json.dumps(record))
            with (
                patch.object(review, "STATE", state),
                patch.object(review, "identity", return_value="new"),
            ):
                self.assertIsNone(review.process("backend"))

    def test_previous_boot_pid_is_not_signaled_even_if_pid_and_time_match(self):
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary)
            record = {"pid": 1234, "identity": "same", **review.namespace_record()}
            record["boot_id"] = "previous boot"
            (state / "backend.pid.json").write_text(json.dumps(record))
            with (
                patch.object(review, "STATE", state),
                patch.object(review, "identity", return_value="same"),
            ):
                self.assertIsNone(review.process("backend"))

    def test_other_namespace_is_not_mistaken_for_stopped_services(self):
        record = {**review.namespace_record(), "namespace": "a different namespace"}
        with self.assertRaisesRegex(RuntimeError, "host process namespace"):
            review.check_namespace(record)

    def test_inherited_database_configuration_cannot_redirect_review(self):
        with patch.dict(
            review.os.environ,
            {
                "POSTGRES_DB": "production",
                "PGSERVICE": "production",
                "TEST_DATABASE_URL": "production",
            },
        ):
            env = review.environment({"runtime_password": "private"})
        self.assertEqual(env["POSTGRES_DB"], "morix_review_v1")
        self.assertEqual(env["POSTGRES_PORT"], "55441")
        self.assertNotIn("PGSERVICE", env)
        self.assertNotIn("TEST_DATABASE_URL", env)


if __name__ == "__main__":
    unittest.main()
