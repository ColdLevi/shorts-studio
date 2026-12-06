import sys, shutil
dry = '--dry-run' in sys.argv
f = '.github/workflows/make-short.yml'
s = open(f).read()
if 'tools/capture.py' in s:
    print('Already installed.'); sys.exit(0)
a = '      - name: Voice, images and motion (delegated per beat) -> project timeline'
n = s.count(a)
if n != 1:
    print('Anchor found %d times. Nothing was changed.' % n); sys.exit(1)
step = '''      - name: Capture the product site (promo only)
        continue-on-error: true
        timeout-minutes: 8
        run: |
          [ -f job/spec.json ] || exit 0
          python3 tools/capture.py --check job/spec.json || exit 0
          pip install -q playwright
          python3 -m playwright install --with-deps chromium
          python3 tools/capture.py job/spec.json
'''
if dry:
    print('Dry run OK: would insert the capture step.'); sys.exit(0)
shutil.copy(f, f + '.bak-capture')
open(f, 'w').write(s.replace(a, step + a))
try:
    import yaml; yaml.safe_load(open(f))
except ImportError:
    pass
except Exception as e:
    shutil.copy(f + '.bak-capture', f)
    print('YAML check failed (%s). Rolled back. Nothing was changed.' % e); sys.exit(1)
print('Installed.')
