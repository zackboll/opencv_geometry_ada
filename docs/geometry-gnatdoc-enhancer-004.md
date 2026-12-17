# GEOMETRY-GNATDOC-004: wheel qualification and source-view feasibility

**Policy maintenance only. Do not treat this as production adoption or merge
readiness.** The production generator, configuration, Pages workflow, native
and Core authority checks, and historical inputs are unchanged. The independent
v0.1.5 base installer does not accept a v0.1.9 production substitution. This PR
adds a separate, non-publishing qualification path for the exact successor
release. Its delivered commit is identified by the PR and its review request.

## Inputs and baseline

- Geometry `main`: `82be90531cc8e90a16c5a8d6e68cf592512ec3a7` (tree
  `f1b0e9f614050b918f030d007fdfbf45aab37dbe`).
- Official v0.1.5 wheel SHA-256:
  `d712d330f213fc1909a66c47bc2c7e5e15d5ec687222bea3c4922f5243db4247`.
- [Official v0.1.9 release](https://github.com/zackboll/ada-gnatdoc-enhancer/releases/tag/v0.1.9),
  `ada_gnatdoc_enhancer-0.1.9-py3-none-any.whl`, SHA-256
  `62089381b58853a2737c53ad7c3207bc7b6e0e2ff4f006167faa357250e9d811`.
  The downloaded bytes, release asset API digest and release `SHA256SUMS`
  agreed. Both installed distributions and all module/asset bytes verified.
- Alire 2.1.1, GNAT 16.1.0, GPRbuild crate 26.0.1 (executable 26.0.0),
  GNATdoc 26.0.0 (20260415), Core 0.5.0
  `f8aef00c5366b4275ccd3d934f9c73ea5b83cd4f`, Linux OpenCV 4.10.0
  (`imgproc` backend), Python 3.13 and Playwright 1.64.1.

The v0.1.5 production generator ran twice on the baseline. All 481 items were
documented (336 Geometry, 145 Subdiv2D); there were zero GNATdoc warnings and no
coverage gaps. The site had 14 files, nine HTML pages, 138 declaration sections,
182 internal type links and 104 external occurrences for eight Core mappings.
The released v0.1.9 with source browsing disabled produced identical bytes
except for `enhancer_version` in `api/presentation.json`. Therefore the landing,
all five guides, native anchors, search assets and type links in that comparison
were byte-identical. The baseline inventory is in
[evidence](evidence/geometry-gnatdoc-004/baseline-preview.json).

**The existing live Core publisher gate blocks full qualification even on the
unmodified baseline.** Deployment `7507096111`, workflow run `41549115123`, still
serves Core `b4253d4af31f0bacd6c6e2828d4657a9842cb71e`. Its review artifact remains
available, but its `github-pages` artifact (ID `13193152869`, recorded expiry
2026-12-03) is no longer listed and the artifact API returns 404. The gate
rejects it with `CORE_ARTIFACT_PROVENANCE: missing or duplicate artifact:
github-pages`. This is not a v0.1.9 regression. A fresh authenticated Core
publication with both artifacts available is needed; do not substitute retained
evidence or relax the provenance gate. Geometry main's last documentation run
also [timed out](https://github.com/zackboll/opencv_geometry_ada/actions/runs/43558879517)
in its technical campaign; its acceptance check failed and it did not deploy.

## Disposable source-view result (not a production configuration)

The [official schema-2 procedure](https://github.com/zackboll/ada-gnatdoc-enhancer/blob/v0.1.9/docs/source-view.md)
was exercised with the two public library packages staged from `src/`. Only
their original `.ads` and `.adb` bytes were staged. This selection excludes
internal units, separate subunits, Core and C++. The generated pages expose
complete files, including private specification declarations, diagnostic text,
native binding references and implementation helpers. A production change must
review every complete file for publication rather than just its public prefix.

The official sdist's `pin_source_view.py` was run on pristine GNATdoc output.
The generated [prototype pin](evidence/geometry-gnatdoc-004/prototype-native-pin.json)
has SHA-256 `48e40cb2f2ba8a66fd3fa0a575bb32c58b4f85e40730f642e30d626cd0f4a7be`.
The four native artifact hashes and four source hashes were independently
checked. This copy is evidence, not a production authorization manifest.

| Prototype coverage | Geometry | Subdiv2D | Total |
| --- | ---: | ---: | ---: |
| Public packages | 1 | 1 | 2 |
| Published specifications / bodies | 1 / 1 | 1 / 1 | 2 / 2 |
| Public declarations, excluding package headings | 94 | 44 | 138 |
| Specification eligible / verified | 94 / 94 | 44 / 44 | 138 / 138 |
| Public callables with compiler-confirmed bodies | 62 | 25 | 87 |
| Bodies eligible under v0.1.9 / verified | 15 / 15 | 16 / 16 | 31 / 31 |
| Public callable expression completions in spec / body | 0 / 0 | 0 / 0 | 0 / 0 |
| Omitted body links: unsupported or unresolved profile | 47 | 9 | 56 |
| Package-heading specification / body links | 1 / 1 | 1 / 1 | 2 / 2 |
| Source-page links back to API | 0 | 0 | 0 |

The [machine-readable inventory](evidence/geometry-gnatdoc-004/navigation.json)
lists each omission by declaration profile, native anchor, specification line,
compiler body line and unresolved profile parts. Every omitted callable has a
body; none is a genuine absence or an ambiguous body match. The v0.1.9 resolver
does not establish some references through parent/Core visibility, treats
potentially shadowed names conservatively, and supports only integer literal
defaults. It reports these as `unsupported-or-unresolved-profile`. No Ada
source was changed to influence this result. GNAT `.ali` defining-token
records independently corroborated all 31 links and all 56 omitted bodies.

The schema-2 site's inventory, dry-run, enhancement and verification passed.
Two fresh native acquisitions matched; fresh enhancement outputs matched each
other and a repeated enhancement byte for byte. Independent HTML parsing
reconstructed the four complete source files and checked all operation
destinations. The released verifier rejected all six
[prototype integrity mutations](evidence/geometry-gnatdoc-004/negative.json),
including swapped implementation metadata and substituted staged body bytes.
Chromium 159 exercised package and operation navigation in all
eight desktop/mobile, light/dark, JavaScript on/off profiles, including both
`Transform_Points` and `Voronoi_Facets` overloads, direct line links, Back/Forward,
reload, keyboard activation, highlighting and clipboard copying without line
numbers. See the [browser report](evidence/geometry-gnatdoc-004/browser.json).

## Remaining production work

1. Resolve live Core provenance through an independently authenticated Core
   deployment. Complete the baseline and final historical/current/synthetic
   and production browser campaigns; do not infer pass from an isolated run.
2. Resolve the upstream source-to-API gap. Official v0.1.9 source pages contain
   line links and spec/body correspondence but no API return link, even at
   package level. Browser Back is not a source-page link. A qualifying official
   release or an explicit change to the acceptance criterion is needed; no
   Geometry-specific rendering or DOM patch is proposed.
3. In the production adoption change, teach the existing independent
   declaration/coverage readers to handle exactly the authenticated source-link
   insertions between the native headings and snippets. Today the independent
   native reader (which expects immediate adjacency) rejects the schema-2
   prototype. Keep pin and staging validation independent of output metadata,
   including synthetic projections and negative tests. Then enable schema 2
   with a reviewed production manifest and rerun the full gates.

Local native build and tests passed; AUnit reported 562/562 and all six
compiled documentation examples ran. These tests do not fill the gaps above.

## Reproduction

Use the existing [pinned environment](documentation.md) and the following
commands in disposable checkouts. Use absolute paths for `$WORK`, `$BASE`,
`$ENHANCER` (the verified v0.1.9 sdist extracted under `$WORK`) and
`$GNATDOC_PREFIX`. Never commit generated staging, `_site` or virtualenvs.

```sh
gh release download v0.1.9 -R zackboll/ada-gnatdoc-enhancer \
  -p 'ada_gnatdoc_enhancer-0.1.9*' -p SHA256SUMS -D "$WORK/releases"
python3 -m venv "$WORK/v019"
"$WORK/v019/bin/pip" install -r "$BASE/docs/requirements.txt"
"$WORK/v019/bin/python" -I "$PWD/scripts/gnatdoc_migration_policy.py" \
  --qualify-release --install \
  --wheel "$WORK/releases/ada_gnatdoc_enhancer-0.1.9-py3-none-any.whl"
```

From the disposable Geometry checkout with Core 0.5.0 temporarily pinned,
build with `alr -n build`. Copy the four named files byte for byte to
`qualification-public`. Use the source-disabled production TOML and a new
pristine directory outside the publication:

```sh
mkdir -p obj/docs obj/docs-internal "$WORK/pristine/api"
alr -n exec -- "$GNATDOC_PREFIX/bin/gnatdoc" -P docs_api.gpr \
  --backend html --generate public --style leading --warnings \
  -O "$WORK/pristine/api"
"$WORK/v019/bin/python" "$ENHANCER/scripts/pin_source_view.py" \
  --schema-version 2 --source-root "$PWD" --config docs/gnatdoc-enhancer.toml \
  --site "$WORK/pristine" --output "$PWD/docs/source-native-bodies.json"
sha256sum docs/source-native-bodies.json
```

In that disposable checkout only, add `[source_view]` with
`schema_version = 2`, `mode = "public-specifications-and-bodies"`,
`native_manifest = "docs/source-native-bodies.json"` and the printed
`native_manifest_sha256`. Copy the pristine tree to a new site and run the
installed wheel's `inventory`, `enhance --dry-run`, `enhance` and `verify`
with `--source-root "$PWD" --config docs/gnatdoc-enhancer.toml --site` pointing
to that copy. Do not extract an authority pin from an enhanced site.

For the evidence scripts, arrange the disposable build at `$WORK/prototype`,
the pristine tree at `$WORK/pristine` and the enhanced copy at `$WORK/enabled`.
Copy `audit.py` and `browser.cjs` from the evidence directory to `$WORK`.
Run the audit with the v0.1.9 interpreter and redirect its JSON to
`$WORK/navigation.json`. Run `node "$WORK/browser.cjs"` with
`PLAYWRIGHT_MODULE` pointing to Playwright 1.64.1 and Google Chrome available
at `/usr/bin/google-chrome`. Run `negative.py "$WORK"` with the same Python.