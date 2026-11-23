from unittest import mock

from django.test import SimpleTestCase

from api.models import FileWriteError, MunkiRepo
from api.utils.names import safe_name


class SafeNameTests(SimpleTestCase):

    def test_spaces_become_underscores(self):
        self.assertEqual(safe_name('Admin By Request-6.0.0.plist'),
                         'Admin_By_Request-6.0.0.plist')

    def test_every_path_component_is_cleaned(self):
        self.assertEqual(safe_name(' apps /Admin  By\tRequest.pkg'),
                         'apps/Admin_By_Request.pkg')

    def test_clean_names_are_unchanged(self):
        self.assertEqual(safe_name('apps/Firefox-120.0.plist'),
                         'apps/Firefox-120.0.plist')


@mock.patch('api.models._changed')
@mock.patch('api.models.repo')
class NoSpacesOnWriteTests(SimpleTestCase):

    def test_new_file_with_spaces_is_refused(self, repo, _):
        repo.itemlist.return_value = []
        with self.assertRaises(FileWriteError):
            MunkiRepo.write({'name': 'x'}, 'pkgsinfo', 'Admin By Request-6.0.0.plist')
        with self.assertRaises(FileWriteError):
            MunkiRepo.writedata(b'x', 'pkgs', 'Admin By Request.pkg')
        repo.put.assert_not_called()

    def test_existing_file_with_spaces_can_still_be_saved(self, repo, _):
        repo.itemlist.return_value = ['Admin By Request-6.0.0.plist']
        MunkiRepo.write({'name': 'x'}, 'pkgsinfo', 'Admin By Request-6.0.0.plist')
        repo.put.assert_called_once()

    def test_clean_names_skip_the_listing(self, repo, _):
        MunkiRepo.write({'name': 'x'}, 'manifests', 'site_default')
        repo.itemlist.assert_not_called()
        repo.put.assert_called_once()
