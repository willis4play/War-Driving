#!/usr/bin/env python3
"""Tests for insights.py on simulated logs, with a stand-in for Ollama. Run: python test_insights.py"""
import json, os, subprocess, sys, tempfile, threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

HERE, tmp = Path(__file__).resolve().parent, Path(tempfile.mkdtemp())
sent = []


class Fake(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        sent.append(body)
        turn = sum(m['role'] == 'assistant' for m in body['messages'])
        call = lambda n, **k: {'role': 'assistant', 'content': '', 'tool_calls': [{'function': {'name': n, 'arguments': k}}]}
        if body['model'] == 'no-tools' and 'tools' in body:
            return self.reply(400, {'error': 'no-tools does not support tools'})
        if body['model'] == 'no-tools':
            return self.reply(200, {'message': {'role': 'assistant', 'content': 'One-shot summary.'}})
        steps = [call('get_overview'), call('get_finding', number=0), call('get_encounters', device='B-nothere'), call('delete_files', path='/')]
        self.reply(200, {'message': steps[turn] if turn < len(steps) else {'role': 'assistant', 'content': '<think>x</think>B-abcdef is worth checking.'}})

    def reply(self, code, obj):
        self.send_response(code); self.end_headers(); self.wfile.write(json.dumps(obj).encode())


def run(*args, ok=True):
    p = subprocess.run([sys.executable, HERE / 'insights.py', *args, '--json', 'out.json'], cwd=tmp, capture_output=True, text=True, encoding='utf-8', errors='replace')
    assert (p.returncode == 0) == ok, p.stdout + p.stderr
    return json.loads((tmp / 'out.json').read_text(encoding='utf-8')) if ok else p.stderr


subprocess.run([sys.executable, HERE / 'make_demo.py'], cwd=tmp, check=True, capture_output=True)
kinds = lambda r: {(f['kind'], f['level'], f['name']) for f in r['findings']}

t = run('demo-travel.csv')
assert kinds(t) == {('follows', 'look', 'Unlabelled Tag'), ('with_you', 'identify', 'My Watch'), ('follows', 'low', 'Commuter Buds')}, kinds(t)
(tmp / 'known.txt').write_text('02-00-00-00-00-01 My watch\n')
assert 'My Watch' not in str(kinds(run('demo-travel.csv', '--known', 'known.txt')))

h = run('demo-home.csv')
assert {('night_visitor', 'look', 'Unknown Phone'), ('went_quiet', 'low', 'Porch Cam')} <= kinds(h), kinds(h)
assert [f['title'] for f in h['findings'] if f['kind'] == 'busy_night'] == ['Unusual activity on the night of Nov 14'], h['findings']
both = run('demo-travel.csv', 'demo-home.csv', '--home', '36.20,-115.20')
assert {'follows', 'night_visitor'} <= {k[0] for k in kinds(both)}

(tmp / 'x.kml').write_text('<kml/>'); assert 'KML' in run('x.kml', ok=False)
(tmp / 'evil.csv').write_text((tmp / 'demo-travel.csv').read_text().replace('Unlabelled Tag', '<script>alert(1)</script>'))
run('evil.csv'); assert '<script>' not in (tmp / 'insights-report.html').read_text(encoding='utf-8')

server = HTTPServer(('127.0.0.1', 0), Fake)
threading.Thread(target=server.serve_forever, daemon=True).start()
url = f'http://127.0.0.1:{server.server_port}'
r = run('demo-travel.csv', '--ai', 'tools', '--ollama', url)
assert 'not in your logs' in r['ai_summary'] and '<think>' not in r['ai_summary']
results = [json.loads(m['content']) for m in sent[-1]['messages'] if m['role'] == 'tool']
assert len(results) == 4 and results[0]['findings'] and 'error' in results[2] and 'error' in results[3]
assert '02:00:00:00:00' not in json.dumps(sent), 'a real address reached the model'
assert run('demo-travel.csv', '--ai', 'no-tools', '--ollama', url)['ai_summary'] == 'One-shot summary.'
assert 'must point to this computer' in run('demo-travel.csv', '--ai', 'x', '--ollama', 'https://example.com', ok=False)
print('All insights tests passed')
