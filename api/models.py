"""
api/models.py
"""
from django.conf import settings

import sys
import logging
import platform

from api.utils.names import safe_name

LOGGER = logging.getLogger('munkiwebadmin')
MUNKI_REPO_URL = settings.MUNKI_REPO_URL
MUNKI_REPO_PLUGIN = settings.MUNKI_REPO_PLUGIN
MUNKITOOLS_DIR = settings.MUNKITOOLS_DIR

# import munkitools
sys.path.append(MUNKITOOLS_DIR)

try:
    from munkilib.admin import makecatalogslib
    from munkilib.wrappers import (readPlistFromString, writePlistToString)
    from munkilib import munkirepo
except ImportError:
    LOGGER.error('Failed to import munkilib')
    raise

if platform.system() == "Darwin":
    from munkilib.admin.munkiimportlib import find_matching_pkginfo
else:
    from api.utils.munkiimport_linux import find_matching_pkginfo


# connect to the munki repo
try:
    repo = munkirepo.connect(MUNKI_REPO_URL, MUNKI_REPO_PLUGIN)
except munkirepo.RepoError as err:
    print(u'Repo error: %s' % err, file=sys.stderr)
    raise


class FileError(Exception):
    '''Class for file errors'''
    pass


class FileReadError(FileError):
    '''Error reading a file'''
    pass


class FileWriteError(FileError):
    '''Error writing a file'''
    pass


class FileDeleteError(FileError):
    '''Error deleting a file'''
    pass


class FileDoesNotExistError(FileError):
    '''Error when file doesn't exist at pathname'''
    pass


class FileAlreadyExistsError(FileError):
    '''Error when creating a new file at an existing pathname'''
    pass


def _refuse_new_name_with_spaces(kind, pathname):
    '''New files must not have spaces; existing ones may still be saved'''
    if pathname != safe_name(pathname) and pathname not in repo.itemlist(kind):
        raise FileWriteError(
            'File names in the repo must not contain spaces: %s (use %s)'
            % (pathname, safe_name(pathname)))


# kinds whose changes make the catalogs stale (icons: makecatalogs hashes them)
CATALOG_KINDS = ('pkgsinfo', 'icons')


def _changed(kind):
    if kind in CATALOG_KINDS:
        from process.makecatalogs import mark_stale
        mark_stale()


class MunkiRepo(object):
    '''Pseudo-Django object'''
    @classmethod
    def list(cls, kind):
        '''Returns a list of available plists'''
        plists = repo.itemlist(kind)
        return plists
    
    @classmethod
    def get(cls, kind, pathname):
        '''Reads a file and returns the contents'''
        try:
            return repo.get(kind + '/' + pathname)
        except munkirepo.RepoError as err:
            LOGGER.error('Read failed for %s/%s: %s', kind, pathname, err)
            raise FileReadError(err)

    @classmethod
    def read(cls, kind, pathname):
        '''Reads a plist file and returns the plist as a dictionary'''
        try:
            return readPlistFromString(repo.get(kind + '/' + pathname))
        except munkirepo.RepoError as err:
            LOGGER.error('Read failed for %s/%s: %s', kind, pathname, err)
            raise FileReadError(err)
    
    @classmethod
    def write(cls, data, kind, pathname):
        '''Writes a text data to (plist) file'''
        _refuse_new_name_with_spaces(kind, pathname)
        try:
            repo.put(kind + '/' + pathname, writePlistToString(data))
            LOGGER.info('Wrote %s/%s', kind, pathname)
            _changed(kind)
        except munkirepo.RepoError as err:
            LOGGER.error('Write failed for %s/%s: %s', kind, pathname, err)
            raise FileWriteError(err)
        
    @classmethod
    def writedata(cls, data, kind, pathname):
        '''Writes a text data to file'''
        _refuse_new_name_with_spaces(kind, pathname)
        try:
            repo.put(kind + '/' + pathname, data)
            LOGGER.info('Wrote %s/%s', kind, pathname)
            _changed(kind)
        except munkirepo.RepoError as err:
            LOGGER.error('Write failed for %s/%s: %s', kind, pathname, err)
            raise FileWriteError(err)
    
    @classmethod
    def delete(cls, kind, pathname):
        '''Deletes a plist file'''
        try:
            repo.delete(kind + '/' + pathname)
            LOGGER.info('Deleted %s/%s', kind, pathname)
            _changed(kind)
        except munkirepo.RepoError as err:
            LOGGER.error('Delete failed for %s/%s: %s', kind, pathname, err)
            raise FileDeleteError(err)
    
    @classmethod
    def makecatalogs(cls, output_fn=None):
        '''Calls makecatalogs, returns its list of errors and warnings.
        Use process.makecatalogs.run() instead, which holds the lock.'''
        try:
            return makecatalogslib.makecatalogs(repo, {}, output_fn=output_fn)
        except makecatalogslib.MakeCatalogsError as err:
            LOGGER.error('makecatalogs failed: %s', err)
            raise FileError(err)
        
    @classmethod
    def find_matching_pkginfo(cls, pkginfo):
        '''Returns a list of pkginfo items matching a given match string'''
        return find_matching_pkginfo(repo, pkginfo)