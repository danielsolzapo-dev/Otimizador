import unittest
from optimizer import desktop


class DashboardTests(unittest.TestCase):
    def test_startup_functions(self):
        self.assertTrue(callable(desktop.run))
        self.assertTrue(callable(desktop.check_ui))
        self.assertTrue(callable(desktop.Desktop().request))

    def test_packaged_page(self):
        html = desktop.page()
        self.assertIn("pywebviewready", html)
        self.assertIn("function draw()", html)
        self.assertNotIn("/*APP*/", html)
        self.assertNotIn("Dados de demonstração", html)

    def test_bridge(self):
        api = desktop.Desktop()
        self.assertIn("result", api.request("updates"))
        self.assertIn("error", api.request("unknown"))
        self.assertIn("error", api.request("scan", 1))
