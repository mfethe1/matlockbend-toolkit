import importlib.util
import pathlib
import unittest

MODULE_PATH = pathlib.Path("/Users/mfethe/openclaw-shared/workspace/agents/macklemore/scripts/retry_failed_crons.py")
spec = importlib.util.spec_from_file_location("retry_failed_crons", MODULE_PATH)
mod = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(mod)


class RetryFailedCronsTests(unittest.TestCase):
    def test_retries_timeout_reason_without_last_error_text(self):
        job = {
            "enabled": True,
            "state": {
                "lastStatus": "error",
                "lastErrorReason": "timeout",
                "lastRunAtMs": 0,
            },
        }
        should_retry, reason = mod.should_retry_job(job, now_ms=mod.RECENT_RETRY_WINDOW_MS + 1)
        self.assertTrue(should_retry)
        self.assertEqual(reason, "retry")

    def test_skips_recent_failures_to_avoid_retry_loops(self):
        job = {
            "enabled": True,
            "state": {
                "lastStatus": "error",
                "lastError": "fetch failed",
                "lastRunAtMs": 1_000,
            },
        }
        should_retry, reason = mod.should_retry_job(job, now_ms=1_000 + mod.RECENT_RETRY_WINDOW_MS - 1)
        self.assertFalse(should_retry)
        self.assertEqual(reason, "cooldown")

    def test_skips_jobs_already_running(self):
        job = {
            "enabled": True,
            "state": {
                "lastStatus": "error",
                "lastError": "socket hang up",
                "lastRunAtMs": 0,
                "runningAtMs": 123,
            },
        }
        should_retry, reason = mod.should_retry_job(job, now_ms=mod.RECENT_RETRY_WINDOW_MS + 1)
        self.assertFalse(should_retry)
        self.assertEqual(reason, "already-running")


if __name__ == "__main__":
    unittest.main()
