# messy inventory manager
# violates SRP, OCP, has magic numbers, no docs, poor names

import json, math, os

DATA = []
DISC = {
    'A': 0.10,
    'B': 0.20,
    'C': 0.05,
}

def calc(p, q, t):
    base = p * q
    if t in DISC:
        base = base - base * DISC[t]
    if base > 500:
        base = base - 25
    DATA.append({'price': p, 'qty': q, 'type': t, 'total': base})
    return base

def report():
    r = ''
    tot = 0
    for i in DATA:
        r = r + i['type'] + ' x' + str(i['qty']) + ' @ $' + str(i['price']) + ' = $' + str(i['total']) + '\n'
        tot = tot + i['total']
    r = r + '---\nTOTAL: $' + str(round(tot, 2))
    return r

def save(f):
    fh = open(f, 'w')
    json.dump(DATA, fh)
    fh.close()
    print('saved to ' + f)

def load(f):
    global DATA
    fh = open(f)
    DATA = json.load(fh)
    fh.close()

def rm(idx):
    if idx >= 0 and idx < len(DATA):
        DATA.pop(idx)
    else:
        print('bad index')

def stats():
    if len(DATA) == 0:
        return
    vals = [x['total'] for x in DATA]
    avg = sum(vals) / len(vals)
    mx = max(vals)
    mn = min(vals)
    sd = math.sqrt(sum((v - avg) ** 2 for v in vals) / len(vals))
    print('avg=' + str(round(avg, 2)) + ' max=' + str(mx) + ' min=' + str(mn) + ' sd=' + str(round(sd, 2)))

class Mgr:
    def __init__(self):
        self.d = {}
        self.keys = []

    def add(self, k, v):
        self.d[k] = v
        self.keys.append(k)

    def get(self, k):
        return self.d[k]

    def delete(self, k):
        del self.d[k]
        self.keys.remove(k)

    def process(self):
        res = []
        for k in self.keys:
            v = self.d[k]
            if v > 100:
                res.append(k + ':HIGH')
            elif v > 50:
                res.append(k + ':MED')
            else:
                res.append(k + ':LOW')
        return res

    def save_file(self, fn):
        with open(fn, 'w') as f:
            json.dump(self.d, f)

    def load_file(self, fn):
        with open(fn) as f:
            self.d = json.load(f)
        self.keys = list(self.d.keys())

    def export_csv(self, fn):
        with open(fn, 'w') as f:
            f.write('key,value\n')
            for k in self.keys:
                f.write(k + ',' + str(self.d[k]) + '\n')
