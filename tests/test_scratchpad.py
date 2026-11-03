import unittest
from memory.scratchpad import Scratchpad


class ScratchpadTests(unittest.TestCase):
    def test_set_task_and_clear(self):
        sp = Scratchpad()
        sp.set_task("generate compliance report", "gather buyer info")
        self.assertEqual(sp.current_plan, "generate compliance report")
        self.assertEqual(sp.sub_goal, "gather buyer info")
        sp.clear()
        self.assertIsNone(sp.current_plan)
        self.assertIsNone(sp.sub_goal)
        self.assertEqual(sp.working_state, {})

    def test_update_state(self):
        sp = Scratchpad()
        sp.update_state("field_id", "f1")
        sp.update_state("buyer", "Acme Corp")
        self.assertEqual(sp.working_state["field_id"], "f1")
        self.assertEqual(sp.working_state["buyer"], "Acme Corp")

    def test_is_empty(self):
        sp = Scratchpad()
        self.assertTrue(sp.is_empty())
        sp.set_task("some plan")
        self.assertFalse(sp.is_empty())
        sp.clear()
        self.assertTrue(sp.is_empty())

    def test_is_empty_with_working_state(self):
        sp = Scratchpad()
        sp.update_state("key", "value")
        self.assertFalse(sp.is_empty())


if __name__ == "__main__":
    unittest.main()
