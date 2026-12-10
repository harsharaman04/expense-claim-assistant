import unittest
from conversation import ConversationManager

class ConversationManagerTests(unittest.TestCase):
    def setUp(self):
        self.bot = ConversationManager()
        self.sid = self.bot.create_session()

    def send(self, text):
        return self.bot.process_message(self.sid, text)

    def test_new_session_asks_category(self):
        result = self.bot.process_message(None, "I want to submit an expense claim")
        self.assertTrue(result["session_id"])
        self.assertIn("category", result["reply"].lower())

    def test_collects_category_and_asks_amount(self):
        result = self.send("travel")
        self.assertIn("amount", result["reply"].lower())

    def test_collects_amount_when_bare_number_is_answer(self):
        self.send("travel")
        result = self.send("2500")
        self.assertEqual(self.bot.get_claim(self.sid)["amount"], 2500.0)
        self.assertIn("date", result["reply"].lower())

    def test_parses_date(self):
        self.send("travel")
        self.send("2500")
        self.send("05-12-2026")
        self.assertEqual(self.bot.get_claim(self.sid)["date"], "2026-12-05")

    def test_collects_description(self):
        self.send("travel")
        self.send("2500")
        self.send("05-12-2026")
        result = self.send("Purpose: client visit to Chandigarh")
        self.assertEqual(self.bot.get_claim(self.sid)["description"], "client visit to Chandigarh")
        self.assertIn("receipt", result["reply"].lower())

    def test_yes_receipt(self):
        self.send("travel")
        self.send("2500")
        self.send("05-12-2026")
        self.send("Purpose: client visit")
        result = self.send("Yes")
        self.assertEqual(result["status"], "ready_for_validation")
        self.assertIs(self.bot.get_claim(self.sid)["receipt_attached"], True)

    def test_no_receipt(self):
        self.send("travel")
        self.send("2500")
        self.send("05-12-2026")
        self.send("Purpose: client visit")
        result = self.send("No")
        self.assertEqual(result["status"], "ready_for_validation")
        self.assertIs(self.bot.get_claim(self.sid)["receipt_attached"], False)

    def test_correction_amount(self):
        self.send("travel")
        self.send("2500")
        result = self.send("change amount to 3000")
        self.assertEqual(self.bot.get_claim(self.sid)["amount"], 3000.0)
        self.assertIn("date", result["reply"].lower())

    def test_summary(self):
        result = self.send("show my details")
        self.assertIn("Not provided", result["reply"])

    def test_cancel_resets_claim(self):
        self.send("travel")
        result = self.send("cancel")
        self.assertEqual(result["status"], "cancelled")
        self.assertIsNone(self.bot.get_claim(self.sid)["category"])

    def test_empty_message_rejected(self):
        with self.assertRaises(ValueError):
            self.send(" ")

    def test_invalid_date_not_accepted(self):
        self.send("travel")
        self.send("2500")
        result = self.send("31-02-2026")
        self.assertIsNone(self.bot.get_claim(self.sid)["date"])
        self.assertIn("date", result["reply"].lower())

if __name__ == "__main__":
    unittest.main(verbosity=2)
