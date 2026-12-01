import unittest
from agentomatic.context_budget import ContextItem, plan_context


class ContextBudgetTests(unittest.TestCase):
    def test_required_and_priority_fit_with_stable_assembly(self):
        items = [ContextItem('low', 3), ContextItem('policy', 4, True),
                 ContextItem('huge', 20, priority=9),
                 ContextItem('high', 5, priority=8), ContextItem('tail', 1)]
        plan = plan_context(items, window=15, output_reserve=3, overhead=2)
        self.assertEqual(plan.selected, ('policy', 'high', 'tail'))
        self.assertEqual(plan.omitted, ('low', 'huge'))
        self.assertEqual(plan.input_tokens, 12)
        self.assertEqual(plan.remaining_tokens, 0)

    def test_required_overflow_fails_closed(self):
        with self.assertRaisesRegex(ValueError, 'mandatory'):
            plan_context([ContextItem('policy', 8, True)], window=10, output_reserve=3)

    def test_ties_preserve_input_order(self):
        plan = plan_context([ContextItem('a', 2), ContextItem('b', 2)], window=3, output_reserve=1)
        self.assertEqual(plan.selected, ('a',))
        self.assertEqual(plan.omitted, ('b',))

    def test_invalid_budget_and_duplicate_keys(self):
        for kwargs in ({'window': True, 'output_reserve': 1},
                       {'window': 10, 'output_reserve': 0},
                       {'window': 10, 'output_reserve': 1, 'overhead': -1},
                       {'window': 1, 'output_reserve': 2}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                plan_context([], **kwargs)
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            plan_context([ContextItem('a', 1)] * 2, window=10, output_reserve=1)
        with self.assertRaises(ValueError):
            ContextItem('a', True)

    def test_empty_plan_accounts_for_overhead(self):
        plan = plan_context([], window=10, output_reserve=3, overhead=2)
        self.assertEqual((plan.input_tokens, plan.remaining_tokens), (2, 5))
