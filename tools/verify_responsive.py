"""Run the responsive verification from one command, with explicit blocked states.

Default: all source/API gates, browser preflight, real fixture upload/edit/delete,
then the full portal viewport matrix. Uses an existing local server or starts and
stops its own. No package installs, production writes or security-flag changes.
"""
import argparse
from datetime import datetime, timezone
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid

ROOT = Path(__file__).resolve().parents[1]
BASE = 'http://127.0.0.1:8933'
WIDTHS = '320,375,390,430,768,1024,1280,1440,1920'


def result_status(steps, browser):
    if any(item['status'] == 'failed' for item in steps) or browser == 'failed':
        return 'failed'
    if any(item['status'] == 'blocked' for item in steps) or browser != 'passed':
        return 'blocked'
    return 'automated_passed'


def stop_owned_process(process):
    if process.poll() is not None:
        return
    if os.name == 'nt':
        subprocess.run(['taskkill', '/PID', str(process.pid), '/T', '/F'],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
    else:
        import signal
        os.killpg(process.pid, signal.SIGTERM)
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=5)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-only', action='store_true', help='Run source/API checks; overall status remains blocked.')
    parser.add_argument('--browser-executable', type=Path, help='Optional installed Chromium/Chrome/Edge executable.')
    parser.add_argument('--quick', action='store_true', help='390/1440px smoke run; full matrix remains pending.')
    args = parser.parse_args(argv)
    output = ROOT / 'scratch' / ('verification-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ-') + uuid.uuid4().hex[:6])
    output.mkdir(parents=True)
    environment = dict(os.environ, PYTHONUTF8='1', PYTHONUNBUFFERED='1')
    if args.browser_executable:
        environment['NGIS_QA_BROWSER'] = str(args.browser_executable.expanduser().resolve())
    summary = {'status': 'running', 'steps': [], 'browser': 'not_run',
               'matrix': 'quick' if args.quick else 'full', 'physical_devices': 'not_tested'}

    def save():
        (output / 'summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')

    def run(name, command, seconds=120):
        log = output / (name + '.log')
        record = {'name': name, 'status': 'running', 'log': str(log.relative_to(ROOT))}
        summary['steps'].append(record)
        save()
        try:
            with log.open('w', encoding='utf-8') as handle:
                process = subprocess.Popen(command, cwd=ROOT, env=environment, stdout=handle, stderr=subprocess.STDOUT,
                                           start_new_session=os.name != 'nt')
                try:
                    code = process.wait(timeout=seconds)
                except (subprocess.TimeoutExpired, KeyboardInterrupt):
                    stop_owned_process(process)
                    raise
            record.update(status='passed' if code == 0 else 'failed', exit_code=code)
        except (OSError, subprocess.TimeoutExpired) as error:
            record.update(status='blocked', reason=str(error))
        save()
        print(record['status'].upper() + ' ' + name, flush=True)
        return record

    py = sys.executable
    for script in ['test_search_shared.cjs', 'test_responsive_shared.cjs', 'test_materials_shared.cjs', 'test_portal_navigation.cjs', 'test_student_classes.cjs']:
        run(script.removesuffix('.cjs'), [shutil.which('node') or 'node', 'tests/' + script])
    for script in ['test_learning_materials_api.py', 'test_responsive_source.py', 'test_teacher_portal_standards.py', 'test_no_attendance_and_ui_standards.py', 'test_verification_runner.py', 'test_student_main_class.py']:
        run(script.removesuffix('.py'), [py, '-m', 'unittest', 'discover', '-s', 'tests', '-p', script])
    for script in ['tests/check_ux_copy.py', 'tests/portal-routing.test.py', 'tools/check_statusbar.py']:
        run(Path(script).stem, [py, script])

    server = None
    server_log = None
    try:
        if args.source_only:
            summary['reason'] = 'Browser checks explicitly omitted; source checks cannot certify rendered layouts.'
        elif any(step['status'] != 'passed' for step in summary['steps']):
            summary['reason'] = 'Resolve the source/API gate failures before browser verification.'
        else:
            try:
                try:
                    with urllib.request.urlopen(BASE + '/api/health', timeout=3) as response:
                        if response.status != 200:
                            raise RuntimeError('The service on port 8933 is not healthy.')
                except urllib.error.URLError as error:
                    if isinstance(error.reason, PermissionError):
                        raise PermissionError('This execution environment denies local server connections.') from error
                    if not isinstance(error.reason, ConnectionRefusedError):
                        raise
                    server_log = (output / 'server.log').open('w', encoding='utf-8')
                    server = subprocess.Popen([py, '-m', 'flask', '--app', 'server', 'run', '--host', '127.0.0.1', '--port', '8933', '--no-reload'],
                                              cwd=ROOT, env=dict(environment, FLASK_DEBUG='0'), stdout=server_log,
                                              stderr=subprocess.STDOUT, start_new_session=os.name != 'nt')
                    deadline = time.monotonic() + 20
                    while True:
                        try:
                            with urllib.request.urlopen(BASE + '/api/health', timeout=1) as response:
                                if response.status == 200:
                                    break
                        except urllib.error.URLError:
                            pass
                        if server.poll() is not None or time.monotonic() >= deadline:
                            raise RuntimeError('Test server did not become ready; inspect server.log.')
                        time.sleep(0.2)
                if importlib.util.find_spec('playwright') is None:
                    raise RuntimeError('Playwright is not available in this Python environment.')
                preflight = run('browser_preflight', [py, 'tests/browser_support.py'], 25)
                if preflight['status'] != 'passed':
                    preflight['status'] = 'blocked'
                    raise RuntimeError('Browser preflight could not render a page; inspect browser_preflight.log.')
                materials = run('browser_materials', [py, 'tests/probe_learning_materials.py'], 300)
                widths = '390,1440' if args.quick else WIDTHS
                heights = '844' if args.quick else '844,560'
                shell = run('browser_portals', [py, 'tests/probe_global_shell_audit.py', '--widths', widths, '--heights', heights,
                                               '--json', str(output / 'browser-pages.json'), '--screenshots', str(output / 'screenshots')], 21600)
                summary['browser'] = 'passed' if all(item['status'] == 'passed' for item in [materials, shell]) else 'failed'
                if args.quick and summary['browser'] == 'passed':
                    summary['browser'] = 'partial'
                    summary['reason'] = 'Smoke checks passed; run without --quick to complete the full matrix.'
            except (OSError, RuntimeError) as error:
                summary['browser'] = 'blocked'
                summary['reason'] = str(error)
    finally:
        if server is not None:
            stop_owned_process(server)
        if server_log is not None:
            server_log.close()
        summary['status'] = result_status(summary['steps'], summary['browser'])
        save()
    print(summary['status'].upper() + ': ' + str(output / 'summary.json'), flush=True)
    if summary.get('reason'):
        print(summary['reason'], flush=True)
    print('Physical iPhone/PWA/Android testing is a separate, unverified gate.', flush=True)
    return 0 if summary['status'] == 'automated_passed' else (1 if summary['status'] == 'failed' else 2)


if __name__ == '__main__':
    raise SystemExit(main())
