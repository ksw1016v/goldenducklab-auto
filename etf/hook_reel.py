"""ETF 황금알 '후킹형' 릴스 (약 14초).

2026-12-29 성과 분석: 34초 릴스를 평균 3초만 보고 넘김 → 첫 화면이 비어 있던 게 가장 큰 원인.
그래서 이 버전은
  - 0초부터 결과 숫자가 화면에 떠 있고(나타나기 연출 없음), 바로 카운트업 + 흔들림
  - '통장에 그냥 뒀으면 vs 넣었으면' 격차(놓친 돈)로 감정을 먼저 건드리고
  - "끝까지 보면 월 50만원 결과 공개"로 끝까지 보게 만들고
  - 2~3초마다 장면을 끊고, 장면이 바뀔 때마다 '쿵' 효과음
  - 마지막 장면이 첫 장면으로 자연스럽게 이어져 반복 재생(루프)
숫자는 etf/results.json 실제 계산값만 쓴다.
"""
import pathlib
from render import esc, uri
from reel_anim import raw_numbers

ROOT = pathlib.Path(__file__).resolve().parent.parent

HOOK_CSS = """
.frame{background:#FFFDF6}
.hk{display:flex;flex-direction:column;justify-content:center;height:100%;padding-bottom:170px}
.alert{align-self:flex-start;background:#E5484D;color:#fff;font-size:54px;font-weight:900;padding:16px 34px;border-radius:20px;letter-spacing:-1px}
.q{font-size:108px;font-weight:900;line-height:1.2;letter-spacing:-3px;margin-top:40px;color:#1d1d1f}
.q mark{background:linear-gradient(transparent 55%,#FFD43B 55%);color:inherit;padding:0 6px}
.vs{margin-top:56px;display:flex;flex-direction:column;gap:28px}
.vrow{border-radius:34px;padding:36px 44px}
.vrow .vl{font-size:50px;font-weight:700}
.vrow .vv{font-size:150px;font-weight:900;letter-spacing:-4px;line-height:1.05;margin-top:6px;white-space:nowrap}
.vbad{background:#EEF0F3;color:#6b7280}.vbad .vv{text-decoration:line-through;text-decoration-thickness:8px;text-decoration-color:#9aa1ab}
.vgood{background:#1d1d1f;color:#fff}.vgood .vv{color:#FFD43B}
.tease{position:absolute;left:0;right:0;bottom:130px;font-size:54px;font-weight:900;color:#E5484D;text-align:center}
.gap{font-size:76px;font-weight:900;margin-top:70px;color:#1d1d1f;line-height:1.3}
.gapv{font-weight:900;letter-spacing:-8px;color:#E5484D;line-height:1;margin-top:30px;white-space:nowrap}
.gaps{font-size:60px;font-weight:700;color:#4b5563;margin-top:40px;line-height:1.45}
.mega{font-weight:900;letter-spacing:-8px;line-height:1;color:#1d1d1f;margin-top:50px;white-space:nowrap}
.mega.gold{color:#D99A00}
.pr{font-size:58px;font-weight:700;color:#6b7280;margin-top:44px}
.who{font-size:150px;font-weight:900;letter-spacing:-5px;margin-top:40px;line-height:1.05}
.whod{font-size:58px;font-weight:700;color:#374151;margin-top:30px;line-height:1.45}
.dsc{position:absolute;left:0;right:0;bottom:120px;font-size:30px;color:#6b7280;line-height:1.5}
.endq{font-size:120px;font-weight:900;line-height:1.25;letter-spacing:-3px}
.endc{font-size:64px;font-weight:900;color:#E5484D;margin-top:60px}
.hduck{position:absolute;right:60px;bottom:150px;width:340px}
.hk{position:relative}
"""


def _won(v):
    v = round(v)
    if v >= 100_000_000:
        e, m = divmod(v, 100_000_000)
        m //= 10_000
        return f"{e}억 {m:,}만원" if m else f"{e}억원"
    return f"{v // 10_000:,}만원"


def fit(text, mx, width=900):
    """한 줄에 들어가는 가장 큰 글자 크기(한글 1칸, 숫자·기호 0.6칸)."""
    units = sum(1.0 if ord(c) > 0x3000 else 0.6 for c in text)
    return int(min(mx, width / units))


def _label(ep):
    info = next(x for x in ep["slides"] if x["type"] == "etf_info")
    t = info["ticker"]
    return info, (t if not t.isdigit() else info["name"])


def numbers(ep):
    info, label = _label(ep)
    e = raw_numbers(info["ticker"])
    y = [y for y in (5, 10, 20) if e.get(f"v{y}y_10") not in ("", None)][-1]
    m = e[f"invest{y}y_months"]
    return dict(info=info, label=label, e=e, y=y, p10=10 * 10_000 * m, v10=e[f"v{y}y_10"],
                p50=50 * 10_000 * m, v50=e[f"v{y}y_50"], ret=e[f"ret{y}y_pct"])


def scenes_hook(ep):
    n = numbers(ep)
    label, y = esc(n["label"]), n["y"]
    fs = 120 if len(n["label"]) <= 5 else 84
    up = n["v10"] >= n["p10"]
    out = []

    # 1) 0초부터 다 보임: 통장 vs ETF, 숫자는 바로 올라가기 시작
    out.append((f'''<div class="hk"><div class="alert" data-shake="0,0.5,8">⚠️ {y}년 전의 나에게</div>
<div class="q">매달 <mark>10만원</mark>씩<br>{y}년 동안…</div>
<div class="vs"><div class="vrow vbad"><div class="vl">통장에 그냥 뒀으면</div><div class="vv">{_won(n["p10"])}</div></div>
<div class="vrow vgood" data-shake="1.5,0.45,12"><div class="vl">{label}에 넣었으면</div>
<div class="vv" data-count="0.15,1.3" data-from="{n["p10"]}" data-to="{n["v10"]}">{_won(n["p10"])}</div></div></div>
<div class="tease" data-blink="0">끝까지 보면 월 50만원 결과 공개 👀</div></div>''', 3.4))

    # 2) 놓친 돈(격차)을 크게
    diff = n["v10"] - n["p10"]
    sign = "+" if up else "−"
    out.append((f'''<div class="hk"><div class="gap">가만히 있던 사람보다</div>
<div class="gapv" style="font-size:{fit(sign + _won(abs(diff)), 240)}px" data-pop="0" data-shake="0.5,0.4,14">{sign}{_won(abs(diff))}</div>
<div class="gaps">{"이만큼 더 생겼어요" if up else "이만큼 줄었어요"}<br>(수익률 {n["ret"]:+.0f}%)</div></div>''', 2.4))

    # 3) 50만원 버전 공개
    out.append((f'''<div class="hk"><div class="alert">약속한 결과</div>
<div class="q">매달 <mark>50만원</mark>이었다면?</div>
<div class="mega gold" style="font-size:{fit(_won(n["v50"]), 230)}px" data-count="0.3,1.4" data-from="{n["p50"]}" data-to="{n["v50"]}" data-shake="1.75,0.45,14">{_won(n["p50"])}</div>
<div class="pr">넣은 돈 {_won(n["p50"])}</div></div>''', 3.0))

    # 4) 정체 + 안내
    out.append((f'''<div class="hk"><div class="gap">이 ETF의 정체</div>
<div class="who" style="font-size:{fs + 30}px" data-pop="0"><mark>{label}</mark></div>
<div class="whod" data-in="0.3">{esc(n["info"]["desc"])}</div>
<div class="dsc">{y}년 매달 첫 거래일 적립 · 분배금 재투자 · 환율 반영 · 세금·수수료 미반영<br>과거 수익률은 미래 수익을 보장하지 않으며, 추천이 아닌 정보 제공이에요</div></div>''', 2.8))

    # 5) 마무리 → 첫 장면으로 이어짐
    out.append((f'''<div class="hk"><div class="endq">지금 시작하면<br>{y}년 뒤의 나는?</div>
<div class="endc" data-pop="0.3">저장해 두고 다시 보기 📌</div></div>
<img class="hduck" data-pop="0.1" src="{uri("duck.png")}">''', 2.2))
    return out


def cover_hook(ep):
    n = numbers(ep)
    return f'''<div class="hk" style="justify-content:center;padding-bottom:200px">
<div class="alert">⚠️ {n["y"]}년 전의 나에게</div>
<div class="q">매달 <mark>10만원</mark>씩<br>{esc(n["label"])}에 넣었으면</div>
<div class="mega" style="color:#E5484D;font-size:{fit(_won(n["v10"]), 230)}px">{_won(n["v10"])}</div></div>'''


def hook_caption_first_line(ep):
    n = numbers(ep)
    return f"통장에 그냥 뒀으면 {_won(n['p10'])}, {n['label']}에 넣었으면 {_won(n['v10'])} 😳"
