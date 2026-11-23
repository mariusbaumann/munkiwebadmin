'''Repo file names'''
import re


def safe_name(pathname):
    '''Munki tools don't cope well with spaces in repo paths: replace each
    run of whitespace in every path component with an underscore'''
    return '/'.join(re.sub(r'\s+', '_', part.strip())
                    for part in pathname.split('/'))
