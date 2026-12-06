set -e
cd "$(git rev-parse --show-toplevel)"
WF=.github/workflows/make-short.yml
[ -f "$WF" ] || { echo "missing $WF"; exit 1; }
grep -q "id: hf" "$WF" && { echo "already applied"; exit 0; }
cp "$WF" "$WF.pre-hf"

python3 - <<'PY' || { cp .github/workflows/make-short.yml.pre-hf .github/workflows/make-short.yml; echo "patch failed, workflow restored"; exit 1; }
import re, sys
p = '.github/workflows/make-short.yml'
lines = open(p).read().split('\n')
idx = next((i for i, l in enumerate(lines) if 'npx remotion render src/studio-index.ts' in l), None)
if idx is None:
    sys.exit('Remotion render step not found')
j = idx
while j >= 0 and not re.match(r'^\s*- name:', lines[j]):
    j -= 1
if j < 0:
    sys.exit('Remotion step start not found')
ifi = next((k for k in range(j + 1, idx) if re.match(r'^\s+if:', lines[k])), None)
dash = re.match(r'^(\s*)- ', lines[j]).group(1)
key = dash + '  '
hf = f"""{dash}- name: Render with HyperFrames (primary)
{key}id: hf
{key}continue-on-error: true
{key}env:
{key}  HYPERFRAMES_VERSION: "0.9.63"
{key}  HYPERFRAMES_NO_TELEMETRY: "1"
{key}run: |
{key}  set -e
{key}  rm -f job/hf-raw.mp4
{key}  python3 tools/hf_build.py "$PROJECT_ID" --captions "${{CAPTIONS:-auto}}"
{key}  cd job/hf
{key}  HF="npx --yes hyperframes@$HYPERFRAMES_VERSION"
{key}  $HF browser ensure
{key}  $HF render --output ../hf-raw.mp4 --quality high --workers 2
{key}  cd ../..
{key}  mkdir -p remotion/out
{key}  cp job/hf-raw.mp4 remotion/out/short.mp4
{key}  test -s remotion/out/short.mp4
{key}  echo "renderer: HyperFrames" >> "$GITHUB_STEP_SUMMARY\"""".split('\n')
if ifi is not None:
    ind = re.match(r'^(\s*)', lines[ifi]).group(1)
    old = re.sub(r'^\s+if:\s*', '', lines[ifi]).strip()
    if not old or old[0] in '|>':
        sys.exit('existing if: is multi-line, edit by hand')
    m = re.match(r'^\$\{\{\s*(.*?)\s*\}\}$', old)
    if m:
        old = m.group(1)
    lines[ifi] = f"{ind}if: ${{{{ steps.hf.outcome != 'success' && ({old}) }}}}"
else:
    lines.insert(j + 1, f"{key}if: ${{{{ steps.hf.outcome != 'success' }}}}")
lines[j:j] = hf
open(p, 'w').write('\n'.join(lines))
PY

python3 - <<'PY' || { cp .github/workflows/make-short.yml.pre-hf .github/workflows/make-short.yml; echo "YAML invalid, workflow restored"; exit 1; }
try:
    import yaml
except ImportError:
    print("pyyaml not installed, skipping YAML check"); raise SystemExit(0)
yaml.safe_load(open('.github/workflows/make-short.yml'))
print("YAML ok")
PY

git add "$WF"
git commit -m "render: HyperFrames primary, Remotion fallback"
git push origin HEAD
echo "done: pushed $(git rev-parse --abbrev-ref HEAD)"
