"""Bounded Teacher-only layout verification. No material-write or upload workflows. A blocked browser is never a pass."""
import json
import os
from pathlib import Path
import subprocess
import sys
from datetime import datetime, timezone
import uuid

ROOT = Path(__file__).resolve().parents[1]


def main():
    folder = ROOT / 'scratch' / ('teacher-design-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S-') + uuid.uuid4().hex[:6])
    folder.mkdir(parents=True)
    summary = {'status':'running', 'steps':[], 'physical_devices':'not_tested'}
    def save():
        (folder / 'summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    def run(name, command, timeout=60, blocked=False):
        record = {'name':name, 'status':'running'}
        summary['steps'].append(record); save()
        with (folder / (name + '.log')).open('w',encoding='utf-8') as log:
            process = subprocess.Popen(command, cwd=ROOT, env=dict(os.environ, PYTHONUTF8='1'), stdout=log, stderr=subprocess.STDOUT)
            try:
                code = process.wait(timeout=timeout)
                record.update(status='passed' if code == 0 else ('blocked' if blocked and (code == 2 or name == 'browser_preflight') else 'failed'), exit_code=code)
            except subprocess.TimeoutExpired:
                if os.name == 'nt':
                    subprocess.run(['taskkill','/PID',str(process.pid),'/T','/F'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=10)
                else:
                    process.kill()
                record.update(status='blocked',reason='Timed out; owned verification process stopped.')
        save(); print(record['status'].upper() + ' ' + name, flush=True)
        return record['status']
    run('inventory',[sys.executable,'tools/audit_teacher_design.py','--output',str(folder/'inventory.json')])
    for test in ['test_teacher_controls.cjs','test_search_shared.cjs','test_responsive_shared.cjs','test_materials_shared.cjs','test_portal_navigation.cjs','test_student_classes.cjs']:
        run(Path(test).stem,['node','tests/'+test])
    for test in ['test_teacher_portal_standards.py','test_responsive_source.py','test_teacher_design_source.py']:
        run(Path(test).stem,[sys.executable,'-m','unittest','discover','-s','tests','-p',test])
    for test in ['tests/check_ux_copy.py','tests/portal-routing.test.py','tools/check_statusbar.py']:
        run(Path(test).stem,[sys.executable,test])
    ready = run('browser_preflight',[sys.executable,'tests/browser_support.py'],30,blocked=True)
    if ready == 'passed':
        run('teacher_viewports',[sys.executable,'tests/probe_teacher_layout.py',
            '--output',str(folder/'viewports')],3600,blocked=True)
    else:
        summary['pages_tested'] = 0
        summary['reason'] = 'Browser driver did not complete preflight. No rendered layout or screenshot claims.'
    states = [step['status'] for step in summary['steps']]
    summary['status'] = 'failed' if 'failed' in states else ('blocked' if 'blocked' in states else 'automated_passed')
    save(); print(str(folder/'summary.json'),flush=True)
    return 0 if summary['status'] == 'automated_passed' else 2


if __name__ == '__main__':
    raise SystemExit(main())
