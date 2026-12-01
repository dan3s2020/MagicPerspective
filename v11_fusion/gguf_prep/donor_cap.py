# What the donor itself knows: greedy answers (few-shot) on simple GSM8K problems (1-2 steps), final number right?
import sys, json, re, time, subprocess, socket, urllib.request, os
sys.path.insert(0, '/home/claude/work/fusion/v11'); from worlds.plan import problems, norm
GG = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 100
so = socket.socket(); so.bind(('127.0.0.1', 0)); port = so.getsockname()[1]; so.close()
p = subprocess.Popen(['/home/claude/llama/llama-server', '-m', GG, '--port', str(port), '-c', '2048', '-np', '1', '-t', '2', '--no-webui', '--no-warmup', '-lv', '0'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
url = f'http://127.0.0.1:{port}'
for _ in range(240):
    try:
        if json.loads(urllib.request.urlopen(url + '/health', timeout=2).read()).get('status') == 'ok': break
    except Exception: time.sleep(0.5)
tr = [x for x in problems('train') if len(x['steps']) <= 2][:2]
shots = ''.join(f"Question: {x['q']}\nAnswer: " + json.dumps(None)[:0] for x in [])
rows = {json.loads(l)['question']: json.loads(l)['answer'] for l in open('/home/claude/work/eyes_test/train.jsonl')}
shots = ''.join(f"Question: {x['q']}\nAnswer: {rows[x['q']]}\n\n" for x in tr)
test = [x for x in problems('test') if len(x['steps']) <= 2][:N]; ok = 0; t0 = time.time()
for x in test:
    body = {'prompt': shots + f"Question: {x['q']}\nAnswer:", 'n_predict': 160, 'temperature': 0, 'stop': ['\n\nQuestion', 'Question:']}
    r = json.loads(urllib.request.urlopen(urllib.request.Request(url + '/completion', data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'}), timeout=600).read())['content']
    m = re.search(r'####\s*(-?[\d,.]+)', r); ok += int(bool(m) and norm(m.group(1).rstrip('.')) == x['final'])
p.terminate(); print(os.path.basename(GG), 'final right', ok, '/', len(test), f'{time.time() - t0:.0f}s')
