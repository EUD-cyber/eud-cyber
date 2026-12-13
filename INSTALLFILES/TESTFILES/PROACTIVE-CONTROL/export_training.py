"""Create a synthetic private export, or check an existing export's mode (Linux)."""
import argparse
import os
from pathlib import Path
import stat


def create_export(path):
    # O_EXCL refuses existing files, including symlinks. Never overwrite evidence.
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8') as stream:
        stream.write('record_id,classification\nTRAINING-001,synthetic\n')


def check_export(path):
    info = Path(path).lstat()
    return stat.S_ISREG(info.st_mode) and stat.S_IMODE(info.st_mode) == 0o600


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    if os.name != 'posix':
        parser.error('Run on the assigned Linux guest; Windows ACLs are different.')
    try:
        if not args.check:
            create_export(args.path)
        valid = check_export(args.path)
    except OSError as error:
        parser.exit(2, f'ERROR: {error}\n')
    print(('PASS' if valid else 'FAIL') + ': expected a regular file with mode 600')
    raise SystemExit(0 if valid else 1)
