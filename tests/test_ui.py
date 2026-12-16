import tkinter as tk
import unittest
from unittest.mock import patch
from optimizer.ui import OptimizerApp
from optimizer import studio


class NavigationTests(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        self.app = OptimizerApp(self.root)
        self.app._run_task = lambda operation, success, *a, **kw: success(operation())
        self.app.refresh_dashboard()

    def test_every_page(self):
        self.assertEqual(len(self.app.nav_buttons), 10)
        for name in self.app.nav_buttons:
            with self.subTest(page=name):
                self.app.navigate(name)
                self.root.update_idletasks()
                self.assertTrue(self.app.page_area.winfo_children())

    def test_review(self):
        self.app.navigate("Perfis")
        self.assertEqual(len(self.app.review_tree.get_children()), 88)

    def test_readouts(self):
        self.app.navigate("Comparar")
        self.assertEqual(len(self.app.measure_tree.get_children()), 12)
        with patch.object(studio, "programs", return_value=[("Teste","SK","1","PC")]):
            self.app.navigate("Programas")
            self.assertEqual(len(self.app.program_tree.get_children()), 1)

    def test_clean_filter(self):
        self.app.navigate("Limpeza")
        self.app._render_temp([dict(path="a.log", size=12, modified="hoje"), dict(path="b.tmp", size=7, modified="hoje")])
        self.app.temp_type.set("Logs")
        self.assertEqual(len(self.app.cleanup_rows), 1)
        self.app.temp_query.set("c")
        self.assertFalse(self.app.cleanup_rows)

    def test_start_filter(self):
        self.app.navigate("Inicialização")
        self.app._render_startup([dict(name="abc", command="app", scope="PC", manageable=False)])
        self.app.startup_filter.set("Editáveis")
        self.assertFalse(self.app.startup_rows)
