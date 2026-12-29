#!/usr/bin/env python3
"""Back Table Torah - the year-in-review ("Wrapped") page, built from shiurim.json.

build_backtable.py calls build() for each year listed in config.json "wrapped",
so the page updates itself with every publish.
"""
import collections, html, re

MONTHS = "January February March April May June July August September October November December".split()


def build(S, YEAR, gate_head=""):
    """Return the Wrapped page for one year. Lengths come from each shiur's "minutes"."""
    def minutes(s):
        if s.get("minutes"):
            return s["minutes"]
        r = s.get("runtime", "")
        h, mi = re.search(r"(\d+)\s*hr", r), re.search(r"(\d+)\s*min", r)
        return (int(h.group(1)) if h else 0) * 60 + (int(mi.group(1)) if mi else 0)


    E = lambda x: html.escape(str(x), quote=True)
    nums = [s for s in S if s["num"]]
    yr = sorted([s for s in nums if s["date"].startswith(YEAR)], key=lambda s: s["date"])
    per_year = collections.Counter(s["date"][:4] for s in nums)
    years = sorted(per_year)
    tot = sum(minutes(s) for s in yr)
    longest = max(yr, key=minutes)
    months = collections.Counter(int(s["date"][5:7]) for s in yr)
    speakers = collections.Counter(s["speaker"] for s in yr).most_common()
    tags = collections.Counter(t for s in yr for t in s["tags"]).most_common()
    first, last = yr[0], yr[-1]
    alltime_hours = round(sum(minutes(s) for s in nums) / 60)
    start = min(nums, key=lambda s: s["date"])


    def nice(d):
        return f"{MONTHS[int(d[5:7]) - 1]} {int(d[8:])}"


    def hm(m):
        return f"{m // 60} hr {m % 60} min" if m >= 60 else f"{m} min"


    def link(s):
        return f"../shiur-{s['num']}/"


    def hours_text(m):
        h, r = divmod(m, 60)
        frac = {0: "", 15: "¼", 30: "½", 45: "¾"}[min((0, 15, 30, 45), key=lambda q: abs(r - q))]
        return f"{h}{frac}"


    prev_year = str(int(YEAR) - 1)
    best_since = max((y for y in years if y < YEAR and per_year[y] > per_year[YEAR]), default=None)

    # two-part series this year: same title start, consecutive "Part 2"
    pairs = []
    for s in yr:
        t = re.sub(r"\s*[-–(]?\s*part\s*(2|ii)\)?\s*$", "", s["title"], flags=re.I)
        if t != s["title"]:
            p1 = next((x for x in yr if x is not s and x["title"].lower().startswith(t.lower()[:24])), None)
            if p1:
                pairs.append((p1, s, t))
    if not any("Shabbos observance in America" in a["title"] for a, b, t in pairs):
        sa = [s for s in yr if s["title"].startswith("Shabbos observance in America")]
        if len(sa) == 2:
            pairs.insert(0, (sa[0], sa[1], "Shabbos observance in America"))

    # ---------------------------------------------------------------- cards
    cards = []

    cards.append(("navy", f"""
    <p class="kicker">Back Table Torah</p>
    <h1 class="giant">{YEAR}<br><span class="gold">Wrapped</span></h1>
    <p class="lede">A year at the back table, in numbers.</p>
    <p class="hint">Tap, swipe or press → to start</p>"""))

    cards.append(("gold", f"""
    <p class="kicker">This year we met</p>
    <p class="mega">{len(yr)}</p>
    <p class="big">times.</p>
    <p class="lede">From Shiur {first['num']} on {nice(first['date'])} to Shiur {last['num']} on {nice(last['date'])}.</p>"""))

    mx = max(per_year.values())
    bars = "".join(
        f'<li class="{"is-now" if y == YEAR else ""}"><span class="bar-n">{per_year[y]}</span>'
        f'<span class="bar" style="height:{per_year[y] / mx * 100:.0f}%"></span><span class="bar-y">{y}</span></li>'
        for y in years)
    since = f" Our busiest year since {best_since}." if best_since else " Our busiest year yet."
    cards.append(("ink", f"""
    <p class="kicker">The comeback</p>
    <h2>The Back Table is back.</h2>
    <ol class="years" aria-label="Shiurim per year">{bars}</ol>
    <p class="lede">Up from {per_year.get(prev_year, 0)} shiurim in {prev_year} to {len(yr)} in {YEAR}.{since}</p>"""))

    cards.append(("navy", f"""
    <p class="kicker">Together we learned for</p>
    <p class="mega gold">{hours_text(tot)}</p>
    <p class="big">hours.</p>
    <div class="callout">
    <p class="small-caps">Longest shiur of the year</p>
    <a class="title-link" href="{link(longest)}">{E(longest['title'])}</a>
    <p>{E(longest['speaker'])} · {nice(longest['date'])} · {hm(minutes(longest))}</p>
    </div>"""))

    tiles = "".join(
        f'<li class="{"has" if months[i + 1] else ""}{" top" if months[i + 1] == max(months.values()) else ""}">'
        f'<span class="m">{MONTHS[i][:3]}</span><span class="c">{months[i + 1] or "–"}</span></li>'
        for i in range(12))
    busiest = [MONTHS[m - 1] for m, c in months.items() if c == max(months.values())]
    every = all(months[i] for i in range(1, 13))
    cards.append(("paper", f"""
    <p class="kicker">{'Not one month missed' if every else 'Month by month'}</p>
    <h2>{'Every single month.' if every else f'{len(months)} months of shiurim.'}</h2>
    <ol class="months" aria-label="Shiurim per month">{tiles}</ol>
    <p class="lede">{' and '.join(busiest)} led the way with {max(months.values())}.</p>"""))

    smx = speakers[0][1]
    srows = "".join(
        f'<li><span class="who">{E(n)}</span><span class="track"><span style="width:{c / smx * 100:.0f}%"></span></span>'
        f'<span class="cnt">{c}</span></li>' for n, c in speakers)
    tie = [n for n, c in speakers if c == smx]
    head = ("A tie at the top." if len(tie) > 1 else f"{tie[0]} led the way.")
    cards.append(("gold", f"""
    <p class="kicker">At the head of the table</p>
    <h2>{head}</h2>
    <ul class="hbars">{srows}</ul>
    <p class="lede">{len(speakers)} maggidei shiur this year{(' · ' + ' and '.join(tie) + f' gave {smx} each') if len(tie) > 1 else ''}.</p>"""))

    tmx = tags[0][1]
    trows = "".join(
        f'<li><span class="who"><bdi>{E(n)}</bdi></span><span class="track"><span style="width:{c / tmx * 100:.0f}%"></span></span>'
        f'<span class="cnt">{c}</span></li>' for n, c in tags)
    ttop = [n for n, c in tags if c == tmx]
    cards.append(("ink", f"""
    <p class="kicker">What we learned</p>
    <h2>{'History and halacha, neck and neck.' if set(ttop) == {'History', 'הלכה'} else E(ttop[0]) + ' on top.'}</h2>
    <ul class="hbars">{trows}</ul>"""))

    if pairs:
        items = "".join(
            f'<li><a class="title-link" href="{link(b)}" dir="auto">{E(t)}</a>'
            f'<p>{E(a["speaker"])} · {nice(a["date"])} and {nice(b["date"])}</p></li>' for a, b, t in pairs)
        cards.append(("paper", f"""
    <p class="kicker">To be continued…</p>
    <h2>Two-parters.</h2>
    <ul class="stack">{items}</ul>
    <p class="lede">Some topics needed a second Thursday.</p>"""))

    cards.append(("navy", f"""
    <p class="kicker">Bookends</p>
    <div class="callout">
    <p class="small-caps">First of the year · {nice(first['date'])}</p>
    <a class="title-link" href="{link(first)}" dir="auto">{E(first['title'])}</a>
    <p>Shiur {first['num']} · {E(first['speaker'])}</p>
    </div>
    <div class="callout">
    <p class="small-caps">Last of the year · {nice(last['date'])}</p>
    <a class="title-link" href="{link(last)}" dir="auto">{E(last['title'])}</a>
    <p>Shiur {last['num']} · {E(last['speaker'])}</p>
    </div>
    {'<p class="lede">The year went out with a question nobody saw coming.</p>' if YEAR == "2026" else ""}"""))

    if YEAR == "2026":
        cards.append(("gold", f"""
        <p class="kicker">October</p>
        <h2>The archive got a new home.</h2>
        <ul class="facts">
        <li><span>6</span> years of shiurim moved over, searchable by topic and speaker</li>
        <li><span>{sum(1 for s in nums if s['youtube'])}</span> videos</li>
        <li><span>{sum(1 for s in nums if s['pdf'])}</span> source sheets</li>
        </ul>
        <p class="lede">All of it at torahmoment.com/backtable.</p>"""))

    cards.append(("ink", f"""
    <p class="kicker">Since {nice(start['date'])}, {start['date'][:4]}</p>
    <p class="mega gold">{len(nums)}</p>
    <p class="big">shiurim.</p>
    <p class="lede">{int(YEAR) - int(start['date'][:4])} years and about {alltime_hours} hours of Torah, starting with Shiur 1: {E(start['title'])}.</p>"""))

    cards.append(("navy", f"""
    <p class="kicker">{YEAR} · Back Table Torah</p>
    <h1 class="giant">See you<br><span class="gold">Thursday night.</span></h1>
    <div class="actions">
    <a class="btn gold-btn" href="../">Open the archive</a>
    <button type="button" class="btn ghost-btn" id="restart">Watch again</button>
    </div>"""))

    sections = "\n".join(
        f'<section class="card t-{bg}" aria-roledescription="slide" aria-label="{i + 1} of {len(cards)}"{" hidden" if i else ""}>'
        f'<div class="inner">{body}</div></section>' for i, (bg, body) in enumerate(cards))
    segs = "".join('<span><i></i></span>' for _ in cards)

    page = f"""<!doctype html>
    <html lang="en"{' class="bt-locked"' if gate_head else ''}>
    <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
    <meta name="robots" content="noindex, nofollow">
    <title>Back Table Torah · {YEAR} Wrapped</title>
    <meta property="og:title" content="Back Table Torah · {YEAR} Wrapped">
    <meta property="og:description" content="{len(yr)} shiurim, {hours_text(tot)} hours, every month of the year.">
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Source+Serif+4:opsz,wght@8..60,600;8..60,700&family=Inter:wght@400;500;600;700&family=Frank+Ruhl+Libre:wght@500&display=swap">
    <style>
    /* Story cards in the Back Table palette; meaning never rides on color alone (labels and numbers on every mark) */
    :root{{--navy:#1f3a5f;--navy-d:#132740;--gold:#f2b84b;--gold-d:#d89a26;--ink:#141a22;--paper:#f4f6f9;--white:#fff;
    --muted-l:#c9d6e6;--muted-d:#3d4a5c;--serif:'Source Serif 4',Georgia,serif;--sans:Inter,system-ui,-apple-system,'Segoe UI',sans-serif;--he:'Frank Ruhl Libre','Times New Roman',serif}}
    *{{box-sizing:border-box}}
    html,body,.bt-page{{margin:0;height:100%;background:var(--ink);font-family:var(--sans);-webkit-tap-highlight-color:transparent}}
    a{{color:inherit}}
    .stage{{position:relative;height:100%;max-width:520px;margin:0 auto;overflow:hidden;user-select:none}}
    @media (min-width:700px){{.stage{{height:min(100%,920px);top:50%;transform:translateY(-50%);border-radius:18px;box-shadow:0 20px 60px rgba(0,0,0,.45)}}}}
    .progress{{position:absolute;z-index:3;top:0;left:0;right:0;display:flex;gap:4px;padding:calc(12px + env(safe-area-inset-top,0px)) 14px 0}}
    .progress span{{flex:1;height:3px;border-radius:2px;background:rgba(255,255,255,.35);overflow:hidden}}
    .progress i{{display:block;height:100%;width:0;background:#fff;transition:width .3s}}
    .progress span.done i{{width:100%}}
    .card{{position:absolute;inset:0;display:flex;flex-direction:column;justify-content:center;
    padding:64px max(26px,env(safe-area-inset-left,0px)) calc(70px + env(safe-area-inset-bottom,0px)) max(26px,env(safe-area-inset-right,0px));animation:in .45s ease}}
    @keyframes in{{from{{opacity:0;transform:translateY(14px)}}to{{opacity:1;transform:none}}}}
    .inner{{display:flex;flex-direction:column;gap:14px}}
    .t-navy{{background:var(--navy);color:var(--white)}} .t-ink{{background:var(--ink);color:var(--white)}}
    .t-gold{{background:var(--gold);color:var(--ink)}} .t-paper{{background:var(--paper);color:var(--ink)}}
    .t-gold .progress-fix,.t-paper .progress-fix{{}}
    .kicker{{margin:0;font-size:13px;font-weight:600;letter-spacing:.14em;text-transform:uppercase;opacity:.8}}
    h1,h2{{margin:0;font-family:var(--serif);font-weight:700;line-height:1.05;text-wrap:balance}}
    .giant{{font-size:clamp(52px,15vw,84px)}}
    h2{{font-size:clamp(32px,8.5vw,42px)}}
    .mega{{margin:0;font-family:var(--serif);font-weight:700;font-size:clamp(110px,34vw,170px);line-height:.9;font-variant-numeric:tabular-nums}}
    .big{{margin:0;font-family:var(--serif);font-weight:600;font-size:clamp(30px,8vw,40px);line-height:1}}
    .gold{{color:var(--gold)}} .t-gold .gold{{color:var(--navy)}}
    .lede{{margin:0;font-size:17px;line-height:1.5;max-width:34ch;opacity:.92}}
    .hint{{margin:18px 0 0;font-size:14px;opacity:.75}}
    .callout{{border-radius:14px;padding:16px 18px;background:rgba(255,255,255,.08);display:flex;flex-direction:column;gap:4px}}
    .t-gold .callout,.t-paper .callout{{background:rgba(20,26,34,.07)}}
    .callout p{{margin:0;font-size:15px;opacity:.9}}
    .small-caps{{font-size:12px!important;font-weight:700;letter-spacing:.12em;text-transform:uppercase}}
    .title-link{{font-family:var(--serif);font-weight:700;font-size:22px;line-height:1.2;text-decoration:none;unicode-bidi:plaintext}}
    .title-link:hover{{text-decoration:underline}}
    .years{{list-style:none;margin:8px 0 4px;padding:0;display:flex;align-items:flex-end;gap:8px;height:220px}}
    .years li{{flex:1;height:100%;display:flex;flex-direction:column;justify-content:flex-end;align-items:center;gap:6px}}
    .years .bar{{width:100%;border-radius:6px 6px 2px 2px;background:#5b6f8a;min-height:4px}}
    .years .is-now .bar{{background:var(--gold)}}
    .bar-n{{font-weight:700;font-size:15px;font-variant-numeric:tabular-nums}}
    .bar-y{{font-size:12px;opacity:.75;font-variant-numeric:tabular-nums}}
    .years .is-now .bar-y,.years .is-now .bar-n{{opacity:1;color:var(--gold);font-weight:700}}
    .months{{list-style:none;margin:6px 0;padding:0;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px}}
    .months li{{border-radius:12px;padding:10px 8px;background:#e3e8ef;display:flex;flex-direction:column;align-items:center;gap:2px}}
    .months li.has{{background:var(--navy);color:#fff}}
    .months li.top{{background:var(--gold);color:var(--ink);outline:2px solid var(--ink);outline-offset:-2px}}
    .months .m{{font-size:12px;font-weight:600;letter-spacing:.06em;text-transform:uppercase}}
    .months .c{{font-family:var(--serif);font-size:26px;font-weight:700;font-variant-numeric:tabular-nums}}
    .hbars{{list-style:none;margin:6px 0;padding:0;display:flex;flex-direction:column;gap:10px}}
    .hbars li{{display:grid;grid-template-columns:minmax(0,10.5em) 1fr 2ch;gap:10px;align-items:center;font-size:15px}}
    .who{{font-weight:600;text-align:left;line-height:1.25}}
    .who bdi{{font-family:var(--he),var(--sans)}}
    .t-ink .who[dir=auto],.hbars .who{{font-family:var(--sans)}}
    .track{{height:14px;border-radius:7px;background:rgba(127,127,127,.25);overflow:hidden}}
    .track span{{display:block;height:100%;border-radius:7px;background:currentColor;opacity:.9}}
    .t-ink .track span{{background:var(--gold);opacity:1}}
    .cnt{{font-weight:700;text-align:end;font-variant-numeric:tabular-nums}}
    .stack{{list-style:none;margin:4px 0;padding:0;display:flex;flex-direction:column;gap:12px}}
    .stack li{{border-radius:14px;padding:14px 16px;background:#fff;border:1px solid #dde3ea}}
    .stack p{{margin:4px 0 0;font-size:14px;color:var(--muted-d)}}
    .facts{{list-style:none;margin:4px 0;padding:0;display:flex;flex-direction:column;gap:10px;font-size:18px}}
    .facts span{{display:inline-block;min-width:2.6ch;font-family:var(--serif);font-weight:700;font-size:34px;margin-inline-end:8px;font-variant-numeric:tabular-nums}}
    .actions{{display:flex;flex-wrap:wrap;gap:10px;margin-top:10px}}
    .btn{{display:inline-flex;align-items:center;min-height:48px;padding:0 22px;border-radius:10px;font:inherit;font-weight:600;font-size:16px;text-decoration:none;cursor:pointer}}
    .gold-btn{{background:var(--gold);color:var(--ink);border:none}}
    .ghost-btn{{background:transparent;color:#fff;border:1px solid rgba(255,255,255,.5)}}
    [dir=auto]{{unicode-bidi:plaintext}}
    .stage{{cursor:pointer}}
    .pager{{position:absolute;z-index:3;bottom:calc(10px + env(safe-area-inset-bottom,0px));left:0;right:0;display:flex;align-items:center;justify-content:center;gap:18px;color:rgba(255,255,255,.75)}}
    .pg{{width:44px;height:44px;border-radius:50%;border:1px solid currentColor;background:transparent;color:inherit;font-size:24px;line-height:1;cursor:pointer}}
    .pg:focus-visible,.btn:focus-visible,.title-link:focus-visible{{outline:3px solid var(--gold);outline-offset:3px}}
    .counter{{margin:0;min-width:5ch;text-align:center;font-size:13px;letter-spacing:.08em;font-variant-numeric:tabular-nums}}
    .stage.light .pager{{color:rgba(20,26,34,.7)}}
    .stage.light .progress span{{background:rgba(20,26,34,.2)}} .stage.light .progress i{{background:var(--ink)}}
    [hidden]{{display:none!important}}
    @media (prefers-reduced-motion:reduce){{.card{{animation:none}}.progress i{{transition:none}}}}
    </style>
    {gate_head}
    </head>
    <body>
    <div class="bt-page">
    <main class="stage" id="stage">
    <div class="progress" aria-hidden="true">{segs}</div>
    {sections}
    <div class="pager"><button type="button" class="pg back" aria-label="Previous">‹</button><p class="counter" id="counter" aria-live="polite"></p><button type="button" class="pg fwd" aria-label="Next">›</button></div>
    </main>
    <script>
    (function () {{
      var cards = [].slice.call(document.querySelectorAll('.card'));
      var segs = [].slice.call(document.querySelectorAll('.progress span'));
      var stage = document.getElementById('stage'), counter = document.getElementById('counter');
      var i = 0;
      function show(n) {{
        i = Math.max(0, Math.min(cards.length - 1, n));
        cards.forEach(function (c, k) {{ c.hidden = k !== i; }});
        segs.forEach(function (s, k) {{ s.classList.toggle('done', k <= i); }});
        var light = cards[i].classList.contains('t-gold') || cards[i].classList.contains('t-paper');
        stage.classList.toggle('light', light);
        counter.textContent = (i + 1) + ' / ' + cards.length;
      }}
      document.querySelector('.pg.fwd').addEventListener('click', function (e) {{ e.stopPropagation(); show(i + 1); }});
      document.querySelector('.pg.back').addEventListener('click', function (e) {{ e.stopPropagation(); show(i - 1); }});
      stage.addEventListener('click', function (e) {{
        if (e.target.closest('a, button')) return;
        var r = stage.getBoundingClientRect();
        show(i + (e.clientX - r.left < r.width * 0.3 ? -1 : 1));
      }});
      document.addEventListener('keydown', function (e) {{
        if (e.key === 'ArrowRight' || e.key === ' ' || e.key === 'PageDown') {{ e.preventDefault(); show(i + 1); }}
        if (e.key === 'ArrowLeft' || e.key === 'PageUp') {{ e.preventDefault(); show(i - 1); }}
      }});
      var x0 = null;
      stage.addEventListener('touchstart', function (e) {{ x0 = e.touches[0].clientX; }}, {{ passive: true }});
      stage.addEventListener('touchend', function (e) {{
        if (x0 === null) return; var dx = e.changedTouches[0].clientX - x0; x0 = null;
        if (Math.abs(dx) > 50) show(i + (dx < 0 ? 1 : -1));
      }});
      var r = document.getElementById('restart'); if (r) r.addEventListener('click', function () {{ show(0); }});
      show(0);
    }})();
    </script>
    </div>
    </body>
    </html>
    """
    return page
