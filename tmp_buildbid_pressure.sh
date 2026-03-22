#!/usr/bin/env bash
set -euo pipefail
repo=/Users/mfethe/bidcraft
cd "$repo"
run_dir=$(mktemp -d /tmp/buildbid-pressure.XXXXXX)
echo "RUN_DIR=$run_dir"
(git pull --rebase) 2>&1 | tee "$run_dir/git_pull.log"
run_step() {
  local name="$1"; shift
  local logfile="$run_dir/${name}.log"
  set +e
  "$@" > >(tee "$logfile") 2> >(tee -a "$logfile" >&2)
  local exit_code=$?
  set -e
  echo "$exit_code" > "$run_dir/${name}.exit"
  echo "STEP_EXIT $name=$exit_code"
}
run_step test_unit npm run test:unit
run_step test_integration npm run test:integration
run_step test_security npm run test:security
run_step lint npm run lint
run_step build npm run build
python3 - <<'PY' "$run_dir"
import json, pathlib, re, sys
run_dir = pathlib.Path(sys.argv[1])
ansi = re.compile(r"\x1b\[[0-9;]*m")
def clean(s): return ansi.sub('', s)
def text(name):
    p = run_dir / f"{name}.log"
    return clean(p.read_text(errors='ignore')) if p.exists() else ''
def exit_code(name):
    p = run_dir / f"{name}.exit"
    return int(p.read_text().strip()) if p.exists() else None

def parse_vitest(name):
    log = text(name)
    res = {"exit_code": exit_code(name), "files": {"passed": 0, "failed": 0, "skipped": 0, "total": 0}, "tests": {"passed": 0, "failed": 0, "skipped": 0, "todo": 0, "total": 0}, "failures": []}
    m = re.search(r"Test Files\s+(.+?)\((\d+)\)", log)
    if m:
        segment,total = m.groups(); res["files"]["total"] = int(total)
        for n,label in re.findall(r"(\d+)\s+(passed|failed|skipped)", segment): res["files"][label]=int(n)
    m = re.search(r"Tests\s+(.+?)\((\d+)\)", log)
    if m:
        segment,total = m.groups(); res["tests"]["total"] = int(total)
        for n,label in re.findall(r"(\d+)\s+(passed|failed|skipped|todo)", segment): res["tests"][label]=int(n)
    for line in log.splitlines():
        if re.match(r"\s*FAIL\s", line):
            res["failures"].append(line.strip())
    return res

def parse_lint():
    log = text('lint')
    ec = exit_code('lint')
    warnings = errors = 0
    m = re.search(r"(\d+) problems? \((\d+) errors?, (\d+) warnings?\)", log)
    if m:
        _, e, w = m.groups(); errors = int(e); warnings = int(w)
    else:
        m = re.search(r"(\d+) errors?", log)
        if m: errors = int(m.group(1))
        m = re.search(r"(\d+) warnings?", log)
        if m: warnings = int(m.group(1))
    return {"exit_code": ec, "warnings": warnings, "errors": errors}

def parse_build():
    log = text('build')
    ec = exit_code('build')
    compiled_clean = ec == 0 and ('Compiled successfully' in log or 'Generating static pages' in log or 'Route (app)' in log or 'Collecting page data' in log)
    return {"exit_code": ec, "ok": ec == 0, "compiled_clean": compiled_clean}
summary = {"test_unit": parse_vitest('test_unit'), "test_integration": parse_vitest('test_integration'), "test_security": parse_vitest('test_security'), "lint": parse_lint(), "build": parse_build()}
(run_dir/'summary.json').write_text(json.dumps(summary, indent=2))
print('SUMMARY_JSON_START')
print(json.dumps(summary, indent=2))
print('SUMMARY_JSON_END')
PY
urls=(
'https://buildbid.app'
'https://buildbid.app/api/health'
'https://buildbid.app/login'
'https://buildbid.app/demo'
'https://buildbid.app/demo-3d'
'https://buildbid.app/demo-enterprise'
'https://buildbid.app/vision'
'https://buildbid.app/image-to-3d'
'https://buildbid.app/upload'
'https://buildbid.app/quote'
'https://buildbid.app/about'
'https://buildbid.app/sitemap.xml'
'https://buildbid.app/robots.txt'
)
: > "$run_dir/curls.txt"
for url in "${urls[@]}"; do
  code=$(curl -sS -o /dev/null -w '%{http_code}' "$url" || true)
  echo "$code $url" | tee -a "$run_dir/curls.txt"
done
echo "RUN_DIR_FINAL=$run_dir"
