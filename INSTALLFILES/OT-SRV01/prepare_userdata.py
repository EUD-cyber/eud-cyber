"""Render a fresh, self-contained OT foundation snippet from this checkout."""
import argparse
import os
from pathlib import Path
import tempfile


def render(output):
    content = Path(__file__).with_name('OT-SRV01_userdata.yaml').read_text(encoding='utf-8')
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix='.ot-srv01-', dir=output.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as stream:
            stream.write(content)
        os.chmod(name, 0o600)
        os.replace(name, output)
    finally:
        if os.path.exists(name): os.unlink(name)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('output', type=Path)
    render(parser.parse_args().output)
