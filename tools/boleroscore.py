# boleroscore.py — ボレロの総譜（Nicolas Sceaux、github.com/nsceaux/ravel_bolero、CC0）から旋律を読む
import os, re
SRC = open(os.environ.get('SRC', '/home/claude/nsceaux/ravel_bolero') + '/common.ily').read()
STEP = dict(do=0, re=2, mi=4, fa=5, sol=7, la=9, si=11)
def body(name):
    s = SRC[re.search(r'^' + name + r' =', SRC, re.M).start():]; i = s.index('#{') + 2 if s[:400].find('#{') >= 0 and 'define-music' in s[:200] else s.index('{') + 1
    return s[i:s.index('#}')] if 'define-music' in s[:200] else s[i:s.index('\n}')]
def parse(s):   # 絶対音高・長さの引きつぎ・3連・タイだけを読む
    s = re.sub(r'%.*', '', s); s = re.sub(r"\\once\\override[^\n]*", '', s); s = re.sub(r'\\new Voice << \$voice-modifier \{([^}]*)\} >>', r'\1', s); s = re.sub(r'\\noBeam|\\breathe|\$voice-modifier|[\^_]_|\^>|->|-_|-\.', ' ', s)
    out, t, d, tr, tie = [], 0., 1., 1., False
    for m in re.finditer(r"\\tuplet 3/2 \{|\}|(do|re|mi|fa|sol|la|si|r|s(?![a-z]))(dd|d|bb|b)?([',]*)[!?]?(\d+\.?)?(\*2/3)?|~", s):
        k = m.group(0)
        if k.startswith('\\tuplet'): tr = 2 / 3
        elif k == '}': tr = 1.
        elif k == '~': tie = True
        else:
            if m.group(4): d = 4 / int(m.group(4).rstrip('.')) * (1.5 if m.group(4).endswith('.') else 1)
            L = d * tr * (2 / 3 if m.group(5) else 1)
            if m.group(1) in 'rs':
                if out: out[-1][1] += L   # 休みの間も板は続く
            else:
                p = 48 + STEP[m.group(1)] + {'d': 1, 'dd': 2, 'b': -1, 'bb': -2, None: 0}[m.group(2)] + 12 * (m.group(3).count("'") - m.group(3).count(','))
                if tie and out and out[-1][2] == p: out[-1][1] += L
                else: out.append([t, L, p])
            tie = False; t += L
    return out, t
R1 = [.5] + [1 / 6] * 3 + [.5] + [1 / 6] * 3 + [.5, .5]; R2 = [.5] + [1 / 6] * 3 + [.5] + [1 / 6] * 9; assert abs(sum(R1 + R2) - 6) < 1e-9
def themeA(): return [tuple(x) for x in parse(body('themeA'))[0]]
def snare(b0, b1):
    o, t = [], 0.
    while t < b1:
        for d in R1 + R2: o.append((t, d, 67)); t += d
    return [n for n in o if b0 <= n[0] < b1]
