"""Exercise official v0.1.9 integrity on disposable copies of the prototype."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def check(work):
    results = {}
    for case in ('missing body page', 'body text', 'unapproved page',
                 'staged body', 're-sealed source output', 'wrong native anchor'):
        with tempfile.TemporaryDirectory() as directory:
            temp = Path(directory)
            source = temp / 'source'
            source.mkdir()
            for name in ('docs', 'qualification-public'):
                shutil.copytree(work / 'prototype' / name, source / name)
            site = temp / 'site'
            shutil.copytree(work / 'enabled', site)
            body = site / 'api/source/qualification-public/opencv-geometry.adb.html'
            if case == 'missing body page':
                body.unlink()
            elif case == 'body text':
                body.write_text(body.read_text().replace('Complete implementation', 'Altered implementation', 1))
            elif case == 'unapproved page':
                body.with_name('internal.adb.html').write_bytes(body.read_bytes())
            elif case == 'staged body':
                staged = source / 'qualification-public/opencv-geometry.adb'
                staged.write_bytes(staged.read_bytes() + b'\n')
            elif case == 're-sealed source output':
                metadata = site / 'api/presentation.json'
                data = json.loads(metadata.read_text())
                declarations = data['source_view']['files'][0]['declarations']
                linked = [d for d in declarations if d.get('anchor') and 'body_line' in d]
                a, b = linked[:2]
                a['body_line'], b['body_line'] = b['body_line'], a['body_line']
                metadata.write_text(json.dumps(data))
            elif case == 'wrong native anchor':
                page = next((site / 'api').glob('4f90*.html'))
                original = page.read_text()
                changed = original.replace('id=15581cf6', 'id=05581cf6', 1)
                if changed == original:
                    raise AssertionError('native mutation not applied')
                page.write_text(changed)
            process = subprocess.run([
                sys.executable, '-m', 'ada_gnatdoc_enhancer', 'verify',
                '--source-root', source, '--site', site,
                '--config', 'docs/gnatdoc-enhancer.toml',
            ], capture_output=True, text=True)
            if process.returncode != 2 or not process.stderr.startswith('gnatdoc-enhancer: '):
                raise AssertionError((case, process))
            results[case] = process.stderr.strip()
    print(json.dumps(results, indent=2))


if __name__ == '__main__':
    check(Path(sys.argv[1]).resolve())