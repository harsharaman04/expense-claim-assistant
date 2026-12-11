import unittest

from expense_service import (
    CATEGORY_LIMITS,
    generate_claim_id,
    process_expense,
    validate_expense,
)


def complete_claim(**overrides):
    claim = {
        "category": "travel",
        "amount": 1200,
        "date": "2026-12-05",
        "description": "Client visit",
        "receipt_attached": True,
    }
    claim.update(overrides)
    return claim


class ExpenseServiceTests(unittest.TestCase):
    def test_valid_claim_within_limit_needs_no_review(self):
        result = validate_expense(complete_claim())
        self.assertTrue(result["valid"])
        self.assertFalse(result["requires_review"])
        self.assertEqual(result["category_limit"], CATEGORY_LIMITS["travel"])

    def test_over_limit_claim_is_flagged_for_review_not_rejected(self):
        result = validate_expense(complete_claim(amount=30000))
        self.assertTrue(result["valid"])
        self.assertTrue(result["requires_review"])
        self.assertTrue(any("exceeds" in flag for flag in result["flags"]))

    def test_missing_receipt_requires_review(self):
        result = validate_expense(complete_claim(receipt_attached=False))
        self.assertTrue(result["valid"])
        self.assertTrue(result["requires_review"])
        self.assertTrue(any("receipt is missing" in flag for flag in result["flags"]))

    def test_invalid_amount_and_date_are_reported(self):
        result = validate_expense(complete_claim(amount=float("nan"), date="31-02-2026"))
        self.assertFalse(result["valid"])
        self.assertTrue(any("amount" in error for error in result["errors"]))
        self.assertTrue(any("date" in error for error in result["errors"]))

    def test_unsupported_category_is_reported(self):
        result = validate_expense(complete_claim(category="entertainment"))
        self.assertFalse(result["valid"])
        self.assertIn("category is not supported", result["errors"])

    def test_claim_id_requires_confirmation_and_valid_claim(self):
        with self.assertRaises(ValueError):
            generate_claim_id(complete_claim())
        with self.assertRaises(ValueError):
            generate_claim_id(complete_claim(amount=0), confirmed=True)
        claim_id = generate_claim_id(complete_claim(), confirmed=True)
        self.assertRegex(claim_id, r"^CLM-[A-F0-9]{10}$")

    def test_process_expense_returns_id_only_when_confirmed(self):
        unconfirmed = process_expense(complete_claim())
        self.assertTrue(unconfirmed["validation"]["valid"])
        self.assertIsNone(unconfirmed["claim_id"])

        confirmed = process_expense(complete_claim(), confirmed=True)
        self.assertRegex(confirmed["claim_id"], r"^CLM-[A-F0-9]{10}$")


if __name__ == "__main__":
    unittest.main()
