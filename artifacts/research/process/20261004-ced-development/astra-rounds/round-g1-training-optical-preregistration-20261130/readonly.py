"""Reject filesystem mutations during the pure preparation subprocesses."""
import os
import sys


def install():
    def check(event, args):
        if event == 'open' and args[2] & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND):
            raise PermissionError('prepare-only refuses writable opens')
        if event in {'os.mkdir','os.rename','os.remove','os.rmdir','os.link','os.symlink',
                     'os.truncate','os.chmod','os.chown','os.utime'}:
            raise PermissionError('prepare-only refuses filesystem mutation')
    sys.addaudithook(check)
