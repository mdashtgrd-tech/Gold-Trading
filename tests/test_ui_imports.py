import unittest


class UiImportTests(unittest.TestCase):
    def test_authentication_and_dashboard_modules_import(self):
        from gold_trade.ui.auth_window import AuthWindow
        from gold_trade.ui.dashboard import Dashboard
        self.assertTrue(callable(AuthWindow))
        self.assertTrue(callable(Dashboard))


if __name__ == "__main__":
    unittest.main()
