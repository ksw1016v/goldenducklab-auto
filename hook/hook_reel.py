"""'후킹편' 릴스: 원고(hook/episodes/NN.json)의 장면 목록으로 14초 안팎 영상을 만든다.

etf/hook_reel.py 와 같은 규칙: 0초부터 핵심 숫자가 보이고, 2~3초마다 장면이 끊기고,
첫 장면에 '끝까지 보면 ○○ 공개' 약속을 걸고, 마지막 장면이 첫 장면으로 이어진다.
장면 종류: open / rows / big / warn / end  (각 항목 설명은 hook/README.md)
"""
from render import esc, uri
from etf.hook_reel import fit

EXTRA_CSS = """
.rws{margin-top:56px;display:flex;flex-direction:column;gap:26px}
.rw{display:flex;justify-content:space-between;align-items:center;background:#fff;border:4px solid #E5E7EB;border-radius:30px;padding:38px 44px}
.rw .rl{font-size:44px;font-weight:700;color:#374151}
.rw .rv{font-size:74px;font-weight:900;letter-spacing:-2px;white-space:nowrap}
.rw.hi{background:#1d1d1f;border-color:#1d1d1f}.rw.hi .rl{color:#fff}.rw.hi .rv{color:#FFD43B}
.rw.sum{border-color:#E5484D}.rw.sum .rv{color:#E5484D}
.wl{font-size:58px;font-weight:700;line-height:1.45;margin-top:44px;color:#1d1d1f}
.wl b{color:#E5484D}
.bigsub{font-size:60px;font-weight:800;color:#374151;margin-top:36px;line-height:1.4}
.kk{font-size:64px;font-weight:900;color:#4b5563;margin-top:40px}
"""


def _big(text, mx, red=True):
    return f'font-size:{fit(text, mx)}px;color:{"#E5484D" if red else "#1d1d1f"}'


def scenes_hook(ep):
    out = []
    for s in ep["scenes"]:
        k, d = s["type"], s.get("dur", 2.6)
        if k == "open":
            big = s["big"]
            cnt = (f' data-count="0.1,{s.get("count_dur", 1.1)}" data-from="{s["count_from"]}" data-to="{s["count_to"]}"'
                   if "count_to" in s else "")  # 원 단위 → 화면에는 '○○만원'으로 올라감
            out.append((f'''<div class="hk"><div class="alert" data-shake="0,0.5,8">{esc(s["alert"])}</div>
<div class="q">{s["q"]}</div>
<div class="gapv" style="{_big(big, 260)}"{cnt} data-pop="0" data-shake="0.45,0.5,16">{esc(big)}</div>
<div class="bigsub">{s.get("sub", "")}</div>
<div class="tease" data-blink="0">{esc(s["tease"])}</div></div>''', d))
        elif k == "rows":
            rows = "".join(f'<div class="rw {r[2] if len(r) > 2 else ""}" data-pop="{0.15 + 0.45 * i:.2f}"><span class="rl">{esc(r[0])}</span>'
                           f'<span class="rv">{esc(r[1])}</span></div>' for i, r in enumerate(s["rows"]))
            out.append((f'''<div class="hk">{f'<div class="alert">{esc(s["alert"])}</div>' if s.get("alert") else ""}
<div class="q" style="font-size:96px">{s["title"]}</div><div class="rws">{rows}</div>
{f'<div class="dsc">{s["note"]}</div>' if s.get("note") else ""}</div>''', d))
        elif k == "big":
            out.append((f'''<div class="hk"><div class="gap">{s["kick"]}</div>
<div class="gapv" style="{_big(s["value"], 230, s.get("red", True))}" data-pop="0" data-shake="0.5,0.4,14">{esc(s["value"])}</div>
<div class="gaps">{s.get("sub", "")}</div></div>''', d))
        elif k == "warn":
            lines = "".join(f'<div class="wl" data-in="{0.2 + 0.5 * i:.2f}">{x}</div>' for i, x in enumerate(s["lines"]))
            out.append((f'''<div class="hk"><div class="alert" data-shake="0,0.4,8">{esc(s["alert"])}</div>
<div class="q" style="font-size:96px">{s["title"]}</div>{lines}</div>''', d))
        elif k == "end":
            out.append((f'''<div class="hk"><div class="endq">{s["q"]}</div>
<div class="endc" data-pop="0.3">{esc(s["cta"])}</div>
{f'<div class="dsc">{s["disc"]}</div>' if s.get("disc") else ""}</div>
<img class="hduck" style="bottom:420px;width:280px" data-pop="0.1" src="{uri("duck.png")}">''', d))
    return out


def cover_hook(ep):
    s = ep["scenes"][0]
    return f'''<div class="hk" style="padding-bottom:200px"><div class="alert">{esc(s["alert"])}</div>
<div class="q">{s["q"]}</div><div class="gapv" style="{_big(s["big"], 260)}">{esc(s["big"])}</div>
<div class="bigsub">{s.get("sub", "")}</div></div>'''
