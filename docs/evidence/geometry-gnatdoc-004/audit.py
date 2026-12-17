"""Audit the prototype with Python's HTML parser and fresh GNAT ALI records."""
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import urljoin

ROOT = Path(__file__).resolve().parent
SRC = ROOT / 'prototype/src'
SITE = ROOT / 'enabled'
FILES = dict(zip(('OpenCV.Geometry', 'OpenCV.Geometry.Subdiv2D'),
                 ('opencv-geometry', 'opencv-geometry-subdiv2d'), strict=True))


class Page(HTMLParser):
    def __init__(self, name):
        super().__init__()
        self.heading = None
        self.links = []
        self.code = False
        self.text = []
        self.ids = set()
        self.feed((SITE / name).read_text())

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if 'id' in attrs:
            assert attrs['id'] not in self.ids
            self.ids.add(attrs['id'])
        if tag in ('h1', 'h4'):
            self.heading = attrs.get('id')
        if tag == 'a':
            self.links.append((self.heading, attrs))
        if tag == 'code':
            self.code = True

    def handle_endtag(self, tag):
        if tag == 'code':
            self.code = False

    def handle_data(self, data):
        if self.code:
            self.text.append(data)


def compiler_records(stem):
    ali = ROOT / 'prototype/obj/development' / (stem + '.ali')
    text = ali.read_text().replace('\n. ', ' ')
    blocks = dict((name, (num, data)) for num, name, data in re.findall(
        r'^X (\d+) (\S+)\n(.*?)(?=^X |\Z)', text, re.M | re.S))
    body_id = blocks[stem + '.adb'][0]
    result = {}
    for match in re.finditer(r'^(\d+)(\w)(\d+)\*([^\s{<(\[]+)(.*)$',
                             blocks[stem + '.ads'][1], re.M):
        line, kind, column, name, record = match.groups()
        if kind not in 'UV':
            continue
        refs = re.findall(r'(?:(\d+)\|)?(\d+)([a-z=<>^])(\d+)', record.split('}', 1)[-1])
        # For functions the return-type reference in {...} is not a body
        # reference. Procedures may start with formal-parameter references.
        file = blocks[stem + '.ads'][0]
        body = []
        for explicit, refline, refkind, refcol in refs:
            file = explicit or file
            if file == body_id and refkind == 'b':
                body.append((int(refline), int(refcol)))
        assert len(body) == 1, (stem, name, line, body)
        result[int(line)] = (name, int(column), *body[0])
    return result


def digest(data):
    return hashlib.sha256(data).hexdigest()


def audit():
    from ada_gnatdoc_enhancer.body_inventory import parse_unit
    from ada_gnatdoc_enhancer.body_destinations import profile, resolver

    def source(stem, suffix):
        return (SRC / (stem + suffix)).read_bytes()

    manifest = json.loads((SITE / 'api/presentation.json').read_text())['source_view']
    pin = ROOT / 'prototype/docs/source-native-bodies.json'
    evidence = json.loads(pin.read_text())
    assert {p.relative_to(ROOT / 'pristine').as_posix(): digest(p.read_bytes())
            for p in (ROOT / 'pristine/api').iterdir()} == evidence['files']
    assert digest(pin.read_bytes()) == manifest['native_evidence']['native_manifest_sha256']
    assert {p.name for p in (SITE / 'api/source/qualification-public').iterdir()} == {
        stem + ext + '.html' for stem in FILES.values() for ext in ('.ads', '.adb')}
    units = {name.lower(): parse_unit(source(stem, '.ads').decode(), body=False)
             for name, stem in FILES.items()}
    by_package = {}
    for spec in manifest['files']:
        owner = spec['package']
        stem = FILES[owner]
        body, = (b for b in manifest['bodies'] if b['package'] == owner)
        source_pages = []
        for row, ext, key in ((spec, '.ads', 'sources'), (body, '.adb', 'bodies')):
            raw = source(stem, ext)
            assert (ROOT / 'prototype' / row['source']).read_bytes() == raw
            assert evidence[key][row['source']] == {'package': owner, 'sha256': digest(raw)}
            assert row['sha256'] == digest(raw)
            page = Page(row['page'])
            assert ''.join(page.text).encode() == raw
            assert page.ids == {f'L{n}' for n in range(1, len(raw.splitlines()) + 1)}
            source_pages.append(page)
        spec_page, body_page = source_pages
        api_path, = (p.relative_to(SITE).as_posix() for p in (SITE / 'api').glob('*.html')
                     if f'<h1>{owner}</h1>' in p.read_text())
        api = Page(api_path)
        compiler = compiler_records(stem)
        b_lines = source(stem, '.adb').decode().splitlines()
        s_lines = source(stem, '.ads').decode().splitlines()
        specifications = units[owner.lower()]
        implementations = parse_unit(source(stem, '.adb').decode(), body=True)
        parts = owner.lower().split('.')
        ancestors = [units.get('.'.join(parts[:i])) for i in range(len(parts)-1, 0, -1)]
        omitted, linked, expressions = [], [], dict(specification=0, body=0)
        for d in spec['declarations']:
            dest = spec['page'] + '#L' + str(d['line'])
            targets = [urljoin(api_path, a['href']) for anchor, a in api.links
                       if anchor == d['anchor'] and a.get('class') == 'view-source']
            assert dest in targets, d
            if d['kind'] in ('function', 'procedure'):
                name, spec_col, body_lineno, body_col = compiler[d['line']]
                assert d['name'] == owner + '.' + name
                assert re.match(re.escape(name) + r'\b', s_lines[d['line'] - 1][spec_col - 1:])
                assert re.match(re.escape(name) + r'\b', b_lines[body_lineno - 1][body_col - 1:])
                observed = {'name': name, 'specification_line': d['line'],
                            'native_anchor': d['anchor'], 'compiler_body_line': body_lineno}
                header, = (h for h in specifications.headers if h.line == d['line'] and h.name == name.lower())
                implementation, = (h for h in implementations.headers
                                   if h.line == body_lineno and h.name == name.lower())
                expressions['specification'] += header.form == 'expression'
                expressions['body'] += implementation.form == 'expression'
                if 'body_omission' in d:
                    assert targets == [dest], d
                    assert header.form == 'declaration', d
                    resolved = profile(header.profile, resolver(specifications, implementations,
                                       ancestors, header.line, implementation=False))
                    assert not resolved.resolved, d
                    reasons = {formal: [reason for reason, failed in (
                        ('unresolved type mark', subtype is None),
                        ('unsupported non-integer default', default == ('?',))) if failed]
                        for formal, mode, subtype, default in resolved.formals
                        if subtype is None or default == ('?',)}
                    if resolved.result is None:
                        reasons['return type'] = ['unresolved type mark']
                    observed.update(reason=d['body_omission'], unresolved_profile_parts=reasons,
                                    profile=' '.join(header.profile))
                    omitted.append(observed)
                    continue
                assert d['body_line'] == body_lineno, d
                linked.append(observed)
            if 'body_line' in d:
                target = body['page'] + '#L' + str(d['body_line'])
                assert targets == [dest, target], d
                assert target in [urljoin(spec['page'], a['href']) for _, a in spec_page.links], d
                assert dest in [urljoin(body['page'], a['href']) for _, a in body_page.links], d
        assert len(linked) + len(omitted) == len([l for l in compiler if l <= max(
            d['line'] for d in spec['declarations'])]), compiler
        by_package[owner] = dict(declarations=len(spec['declarations']) - 1,
                                 specification_links=len(spec['declarations']) - 1,
                                 callables=len(linked) + len(omitted), body_links=len(linked),
                                 api_path=api_path, specification=spec['page'], body=body['page'],
                                 public_expression_functions=expressions,
                                 package_source_links=2, omissions=omitted, verified=linked,
                                 links_back_to_api=sum(urljoin(p['page'], a['href']).split('#')[0] == api_path
                                     for p, page in ((spec, spec_page), (body, body_page)) for _, a in page.links))
    print(json.dumps(by_package, indent=2))


if __name__ == '__main__':
    audit()