import unittest
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mcp_server.rag.self_rag_check import (
    _answer_is_supported,
    _contains_relevant_terms,
    validate_retrieval_and_answer,
    validate_memory_recall,
)


class SelfRAGMemoryTests(unittest.TestCase):
    def test_none_answer_fails_support_check(self):
        result = _answer_is_supported("What is the REI?", ["REI is 48 hours"], None)
        self.assertFalse(result)

    def test_relevant_terms_pass(self):
        result = _contains_relevant_terms("What is the REI for Herbicide X?", "The REI for Herbicide X is 48 hours")
        self.assertTrue(result)

    def test_irrelevant_terms_fail(self):
        result = _contains_relevant_terms("What is the REI for Herbicide X?", "The weather is sunny today", min_overlap_ratio=0.3)
        self.assertFalse(result)

    def test_validate_memory_recall_filters_irrelevant(self):
        memories = [
            {"content": "REI is 48 hours for Herbicide X"},
            {"content": "The weather is sunny today"},
            {"content": "Re-entry interval must be observed"},
        ]
        result = validate_memory_recall("What is the REI for Herbicide X?", memories)
        self.assertTrue(result["passed"])
        self.assertGreater(result["relevant_count"], 0)
        self.assertGreater(len(result["filtered"]), 0)

    def test_validate_memory_recall_passes_relevant(self):
        memories = [
            {"content": "REI is 48 hours for Herbicide X"},
            {"content": "Re-entry interval must be observed before field work"},
        ]
        result = validate_memory_recall("What is the REI?", memories)
        self.assertTrue(result["passed"])
        self.assertEqual(result["relevant_count"], 2)

    def test_validate_retrieval_none_answer_blocks(self):
        result = validate_retrieval_and_answer(
            query="What is the REI?",
            retrieved_contexts=["REI is 48 hours"],
            generated_answer=None,
        )
        self.assertFalse(result["passed"])
        self.assertEqual(result["status"], "blocked")

    def test_validate_retrieval_irrelevant_context_blocks(self):
        result = validate_retrieval_and_answer(
            query="What is the REI for Herbicide X?",
            retrieved_contexts=["The field has tomatoes planted"],
            generated_answer="The REI is 48 hours",
        )
        self.assertFalse(result["passed"])

    def test_validate_retrieval_passes_when_all_aligned(self):
        result = validate_retrieval_and_answer(
            query="What is the REI for Herbicide X?",
            retrieved_contexts=["The REI for Herbicide X is 48 hours per the safety handbook"],
            generated_answer="The re-entry interval for Herbicide X is 48 hours",
        )
        self.assertTrue(result["passed"])
        self.assertEqual(result["status"], "passed")


if __name__ == "__main__":
    unittest.main()
