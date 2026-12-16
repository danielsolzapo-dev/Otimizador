import unittest
from unittest.mock import patch
from optimizer import optional_apps as apps, desktop


class AppTests(unittest.TestCase):
    key = 'Microsoft.BingWeather'
    package = 'Microsoft.BingWeather_1.0'

    def test_excludes_other_apps(self):
        sample = '[{"Name":"Microsoft.WindowsStore","PackageFullName":"Microsoft.WindowsStore_x"},{"Name":"Microsoft.BingWeather","PackageFullName":"Microsoft.BingWeather_1.0"}]'
        with patch.object(apps, '_powershell', return_value=sample):
            self.assertEqual(apps.inventory(), {self.key:self.package})

    def test_requires_review(self):
        with patch.object(apps, '_powershell') as ps:
            for selection in [[], ['Microsoft.WindowsStore'], ['*'], [self.key], [None]]:
                with self.assertRaises(ValueError):
                    apps.remove(selection, {})
            ps.assert_not_called()

    def test_change_rejected(self):
        with patch.object(apps,'inventory',return_value={self.key:'new'}), patch.object(apps,'_powershell') as ps:
            with self.assertRaises(ValueError):
                apps.remove([self.key], {self.key:self.package})
            ps.assert_not_called()

    def test_only_selected_once(self):
        store={self.key:self.package, "Microsoft.Todos":"Microsoft.Todos_1.2"}
        with patch.object(apps,'inventory',return_value=store), patch.object(apps,'_powershell') as ps, patch.object(apps.core,'_record'):
            ui=desktop.Desktop()
            self.assertEqual(len(ui.request('optional')['result']),2)
            ps.assert_not_called()
            self.assertEqual(ui.request('remove_optional',[self.key])['result'][0][1],'Removido')
            self.assertIn('error', ui.request('remove_optional',[self.key]))
            ps.assert_called_once_with(apps._REMOVE,SK_OPTIONAL_NAME=self.key,SK_OPTIONAL_FULL=self.package)

    def test_maximum_does_not_remove(self):
        with patch.object(desktop.boost,'run') as run, patch.object(apps,'remove') as remove:
            desktop.Desktop().request('max_apply')
            run.assert_called_once_with(maximum=True)
            remove.assert_not_called()
