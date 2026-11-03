import unittest
from memory.short_term_buffer import ShortTermBuffer
from memory.pruning import Msg


class ShortTermBufferTests(unittest.TestCase):
    def test_add_and_prune(self):
        buf = ShortTermBuffer(max_messages=3)
        buf.add("user", "hello")
        buf.add("assistant", "hi there")
        buf.add("tool", '{"result": "ok"}')
        buf.add("user", "thanks")
        self.assertEqual(len(buf.messages), 3)

    def test_type_correctness_after_prune(self):
        buf = ShortTermBuffer(max_messages=2)
        buf.add("user", "msg1")
        buf.add("assistant", "msg2")
        buf.add("tool", "tool output")
        for m in buf.messages:
            self.assertIsInstance(m, Msg)
            self.assertTrue(hasattr(m, "role"))
            self.assertTrue(hasattr(m, "content"))

    def test_overflow_decisions_generated(self):
        buf = ShortTermBuffer(max_messages=1)
        buf.add("user", "routine update")
        buf.add("assistant", "flagged compliance event: restricted chemical approval needed")
        self.assertTrue(len(buf.overflow_decisions) > 0)

    def test_episodic_promotions_populated(self):
        buf = ShortTermBuffer(max_messages=1)
        buf.add("assistant", "compliance violation detected: restricted chemical used")
        buf.add("user", "routine follow-up")
        self.assertTrue(len(buf.episodic_promotions) > 0)

    def test_take_new_overflow_decisions_deduplicates(self):
        buf = ShortTermBuffer(max_messages=1)
        buf.add("user", "first")
        buf.add("user", "second")
        first_call = buf.take_new_overflow_decisions()
        second_call = buf.take_new_overflow_decisions()
        self.assertEqual(len(second_call), 0)
        self.assertTrue(len(first_call) > 0)

    def test_as_transcript(self):
        buf = ShortTermBuffer(max_messages=5)
        buf.add("user", "hello")
        buf.add("assistant", "hi")
        transcript = buf.as_transcript()
        self.assertIn("user: hello", transcript)
        self.assertIn("assistant: hi", transcript)

    def test_messages_returns_copy(self):
        buf = ShortTermBuffer(max_messages=5)
        buf.add("user", "msg")
        msgs = buf.messages
        msgs.clear()
        self.assertEqual(len(buf.messages), 1)


if __name__ == "__main__":
    unittest.main()
