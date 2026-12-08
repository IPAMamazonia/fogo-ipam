"""Top 3 classes (and shares) of each fire from the histogram string, for land cover and tenure separately."""


def parse(h):
    out = {}
    for kv in str(h).split(';'):
        if ':' in kv:
            k, n = kv.split(':')
            out[int(float(k))] = out.get(int(float(k)), 0) + int(n)
    return out


def top3(h):
    """-> dict lulc1,lulc1_share,...,tenure3,tenure3_share (None when there is no such class)."""
    key = parse(h)
    res = {}
    for dim, f in (('lulc', lambda k: k // 10), ('tenure', lambda k: k % 10)):
        m = {}
        for k, n in key.items():
            m[f(k)] = m.get(f(k), 0) + n
        tot = sum(m.values())
        rank = sorted(m.items(), key=lambda kv: (-kv[1], kv[0]))   # ties: lower code first
        for i in range(3):
            c, n = rank[i] if i < len(rank) else (None, None)
            res[f'{dim}{i + 1}'] = c
            res[f'{dim}{i + 1}_share'] = None if c is None else round(n / tot, 4)
    return res


if __name__ == '__main__':
    r = top3('53:6;13:3;56:2;11:1')
    assert (r['lulc1'], r['lulc1_share'], r['lulc2'], r['lulc3']) == (5, 0.6667, 1, None), r
    assert (r['tenure1'], r['tenure1_share'], r['tenure2'], r['tenure3']) == (3, 0.75, 6, 1), r
    print('ok')
