// search_long.js — YouTube の検索結果から、長尺（ショートではない動画）を再生数の多い順に読む
//   11/28 に書いた版は 11/30 に何も返さなかった（枠が ytd-video-renderer → yt-lockup-view-model に変わり、再生数に「回視聴」が付かない）。11/30 に直して動作を確認。
//   持ち主 11/28「長尺がキモ…再現性とやれることで」→ 探す係で長尺も探す
// 使い方（Claude in Chrome）：
//   1. https://www.youtube.com/results?search_query=<語>&sp=<絞りこみ> を開く
//        EgQIBBgD … 今月＋4〜20分 ／ EgQIBBgC … 今月＋20分以上（長尺は伸びるのに日数がかかるので「今月」）
//   2. このファイルの中身を javascript_tool にそのまま渡す
// 出力：再生数 / 公開からの時間 / 長さ / 動画ID（6文字目のあとに空白。つなげて使う） / チャンネル / 題名
// 注意：出力は約1,000字で切られる。URL や「a=b」の形を出力に入れると止められる
await new Promise(r => setTimeout(r, 3000)); window.scrollTo(0, 6000); await new Promise(r => setTimeout(r, 2200));
const pv = s => { const m = (s || '').match(/^([\d.,]+)\s*(万|億)?(\s*回視聴)?$/); if (!m) return 0; return parseFloat(m[1].replace(/,/g, '')) * (m[2] == '万' ? 1e4 : m[2] == '億' ? 1e8 : 1) };
const seen = new Set();
[...document.querySelectorAll('yt-lockup-view-model, ytd-video-renderer')].map(e => {
  const a = e.querySelector('a[href*="watch?v"]'); const id = ((a?.getAttribute('href') || '').split('v=')[1] || '').split('&')[0];
  const p = e.innerText.split(/\n+/).map(x => x.trim()).filter(Boolean).filter(x => x != '新着');
  const len = p.find(x => /^\d+(:\d\d)+$/.test(x)) || '';
  const vi = p.findIndex(x => pv(x) > 0 && !/:/.test(x)); const age = p.find(x => /前$/.test(x)) || '';
  const t = (e.querySelector('h3')?.innerText || p[1] || '').trim().slice(0, 55);
  const ch = vi > 0 ? p[vi - 1].slice(0, 16) : '';
  return { id, v: vi >= 0 ? pv(p[vi]) : 0, age, len, ch, t }
}).filter(o => o.id && o.v && !seen.has(o.id) && seen.add(o.id)).sort((a, b) => b.v - a.v).slice(0, 8)
  .map(o => [o.v, o.age, o.len, o.id.slice(0, 6) + ' ' + o.id.slice(6), o.ch, o.t].join(' / ')).join('\n')
