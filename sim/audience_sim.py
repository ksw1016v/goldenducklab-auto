"""가상 시청자 1,000명 릴스 반응 시뮬레이션 (규칙 기반, 실제 성과로 기준점 보정).

사람마다 나이·투자 경험·관심사·아는 종목·집중력·돈 걱정 정도를 무작위로 만들고,
릴스 후보마다 '첫 1초에 멈출지 → 3초를 넘길지 → 장면마다 남을지 → 저장·댓글·공유·팔로우'를 확률로 굴린다.
기준점: 기존 34초형(A)이 실제 12월 성과(평균 시청 약 3.5초, 저장 약 0.3%, 공유 거의 0)와 맞도록 계수를 맞춤.
※ 사람 마음을 흉내 낸 모형이라 '어느 쪽이 나은지 순위'를 보는 용도. 절대 숫자를 믿으면 안 됨.
"""
import json, sys
import numpy as np

N = 1000
rng = np.random.default_rng(20261229)

# ── 가상 시청자 ─────────────────────────────────────────────
age = rng.choice([24, 29, 34, 39, 45, 52], N, p=[.16, .24, .24, .16, .12, .08])
stage = rng.choice(["없음", "입문", "적립중", "능숙"], N, p=[.30, .32, .28, .10])
stage_k = {"없음": 0, "입문": 1, "적립중": 2, "능숙": 3}
st = np.array([stage_k[s] for s in stage])
attn = rng.beta(2, 5, N)                      # 집중력(낮을수록 빨리 넘김)
stress = rng.beta(2.5, 2.5, N)                # 돈 걱정(공포·공감 소재에 반응)
fomo = rng.beta(2, 3, N)                      # 남들 버는 얘기에 약함
dividend = rng.random(N) < 0.25 + 0.08 * st   # 배당·월배당 관심
saver = rng.random(N) < np.where(st <= 1, .6, .3)   # 적금 위주
debt = rng.random(N) < 0.18                   # 카드값·리볼빙 경험
commenter = rng.beta(1.2, 12, N)              # 댓글 다는 성향
# 아는 이름(익숙함) 확률: 투자 경험이 많을수록 더 앎
know_p = {"삼성전자": .97, "적금": .99, "S&P500": .35 + .18 * st, "SCHD": .10 + .15 * st, "JEPI": .08 + .14 * st,
          "SMH": .02 + .06 * st, "VEA": .01 + .03 * st, "커피": .99, "2008": .55 + .1 * st, "리볼빙": .75,
          "연금저축": .70 + .08 * st, "최저임금": .99, "월세": .9, "ISA": .45 + .15 * st, "KODEX200": .30 + .2 * st, "코스피": .9}
knows = {k: rng.random(N) < np.clip(v, 0, 1) for k, v in know_p.items()}

# ── 후보 릴스 ───────────────────────────────────────────────
# first: 첫 화면 선명도(0~1), shock: 숫자 충격, emo: {감정: 세기}, name: 핵심 이름, len: 초, scenes: 장면 수,
# tease: 끝까지 보게 하는 약속, voice: 음성, save: 저장 가치, debate: 편 가르기 질문, target: 누구에게 맞는 소재
C = {
 "A 기존 34초형 (VEA)":             dict(first=.15, shock=.3, emo={}, name="VEA", len=34, scenes=8, tease=0, voice=0, save=.45, debate=0, target="invest"),
 "B 후킹형 14초 (VEA)":             dict(first=.75, shock=.4, emo={"fomo": .4}, name="VEA", len=14, scenes=5, tease=1, voice=0, save=.4, debate=0, target="invest"),
 "C 삼성전자 vs 적금 10년":          dict(first=.8, shock=.55, emo={"fomo": .7}, name="삼성전자", len=14, scenes=5, tease=1, voice=0, save=.5, debate=.6, target="all"),
 "D 커피값을 S&P500에 20년":        dict(first=.8, shock=.75, emo={"fomo": .6, "공감": .5}, name="커피", len=14, scenes=5, tease=1, voice=0, save=.6, debate=.2, target="all"),
 "E 2008년에 판 사람 vs 버틴 사람":   dict(first=.75, shock=.7, emo={"공포": .8}, name="2008", len=15, scenes=5, tease=1, voice=0, save=.55, debate=.5, target="invest"),
 "F 적금파 vs 주식파 (댓글 투표)":     dict(first=.8, shock=.5, emo={"fomo": .5}, name="적금", len=13, scenes=5, tease=1, voice=0, save=.35, debate=1.0, target="all"),
 "G SMH 1,200만→7,189만원":         dict(first=.8, shock=1.0, emo={"fomo": .8}, name="SMH", len=14, scenes=5, tease=1, voice=0, save=.45, debate=.2, target="invest"),
 "H 월급일기 리볼빙 (갈등 첫 장면)":    dict(first=.75, shock=.5, emo={"공포": .6, "공감": .8}, name="리볼빙", len=15, scenes=5, tease=1, voice=0, save=.5, debate=.3, target="debt"),
 "D+ 커피값 S&P500 + AI 음성":      dict(first=.85, shock=.75, emo={"fomo": .6, "공감": .5}, name="커피", len=15, scenes=5, tease=1, voice=1, save=.6, debate=.2, target="all"),
}


def run(c, seed):
    r = np.random.default_rng(seed)
    fam = knows[c["name"]].astype(float)
    if c["target"] == "invest":
        rel = .25 + .25 * st
    elif c["target"] == "debt":
        rel = .35 + .55 * debt + .2 * stress
    else:
        rel = .55 + .1 * saver + .05 * st
    rel = rel + .6 * c.get("timely", 0)
    emo = sum(v * {"fomo": fomo, "공포": stress, "공감": stress * .6 + .3, "손해": .5 * stress + .5 * fomo}[k] for k, v in c["emo"].items())
    # 1) 첫 1초: 멈추느냐
    z = -1.05 + 0.6 * (1.6 * c["first"] + 1.0 * fam + 0.9 * c["shock"] * (.5 + .5 * fam) + 0.9 * emo + 0.8 * rel + 0.5 * c["voice"] + 1.2 * attn - 1.6)
    stop = r.random(N) < 1 / (1 + np.exp(-z))
    # 2) 장면마다 남을 확률 (약속(tease)·음성은 유지에 도움, 길수록 이탈)
    per = c["len"] / c["scenes"]
    keep = np.clip(.50 + .18 * attn + .10 * c["tease"] + .07 * c["voice"] + .08 * fam + .08 * emo + .05 * rel - .012 * per, .05, .97)
    watched = np.where(stop, 0.0, r.uniform(.3, 1.4, N))        # 안 멈추면 0.3~1.4초 보고 넘김
    done = np.zeros(N, bool)
    for i in range(N):
        if not stop[i]:
            continue
        t = 0.0
        for s in range(c["scenes"]):
            if s > 0 and r.random() > keep[i]:
                t += r.uniform(0, per * .5); break
            t += per
        else:
            done[i] = True
        watched[i] = min(t, c["len"])
    p3 = (watched >= 3).mean()
    # 3) 끝까지 본 사람의 행동
    saveP = np.where(done, np.clip(.004 + .05 * c["save"] * (.4 + st / 3) * (.6 + .8 * dividend * (c["name"] in ("SCHD", "JEPI"))), 0, 1), 0) + np.where(stop & ~done, .002, 0)
    cmtP = np.where(stop, np.clip(commenter * (.25 + 1.6 * c["debate"]) * (1 if done.any() else 0), 0, 1), 0) * np.where(done, 1, .3)
    shrP = np.where(done, .002 + .02 * (c["shock"] * .5 + c["debate"] * .3 + (.4 if "공감" in c["emo"] else 0)), 0)
    folP = np.where(done, .003 + .012 * (c["save"] + .5 * c["voice"]) * (1 - attn * .3), 0)
    act = lambda p: int((r.random(N) < p).sum())
    return dict(stop=stop.mean(), hold3=p3, avg=watched.mean(), done=done.mean(),
                saves=act(saveP), comments=act(cmtP), shares=act(shrP), follows=act(folP))


if len(sys.argv) > 2:
    C = json.load(open(sys.argv[2], encoding="utf-8"))

res = {}
for k, c in C.items():
    rs = [run(c, s) for s in range(5)]          # 5번 굴려 평균
    res[k] = {m: float(np.mean([x[m] for x in rs])) for m in rs[0]}
    res[k]["len"] = c["len"]

# 확산 점수: 인스타가 더 넓게 보여줄지 판단하는 신호(3초 유지·완주·저장·공유·댓글)를 묶은 상대값, A=1.0
def push(x):
    return (x["hold3"] * 2 + x["done"] * 3 + x["saves"] / N * 40 + x["shares"] / N * 60 + x["comments"] / N * 20)
base = push(res[next(k for k in res if k.startswith("A "))])
for k in res:
    res[k]["push"] = push(res[k]) / base

print(f"{'후보':<30}{'멈춤':>6}{'3초유지':>8}{'평균시청':>8}{'완주':>6}{'저장':>5}{'댓글':>5}{'공유':>5}{'팔로우':>6}{'확산':>6}")
for k, x in sorted(res.items(), key=lambda kv: -kv[1]["push"]):
    print(f"{k:<30}{x['stop']:>6.0%}{x['hold3']:>8.0%}{x['avg']:>7.1f}s{x['done']:>6.0%}{x['saves']:>5.0f}{x['comments']:>5.0f}{x['shares']:>5.0f}{x['follows']:>6.0f}{x['push']:>6.1f}")
json.dump(res, open(sys.argv[1] if len(sys.argv) > 1 else "sim/result.json", "w"), ensure_ascii=False, indent=1)
