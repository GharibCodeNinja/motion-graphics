from __future__ import annotations

from ..core import component


@component("question_word", key=lambda at, end, p: [at + 0.3, p.get("flip_at", at + 0.5) + 0.35])
def question_word(v, uid, at, end, bg="light", *, word, flip_at, flip_bg="dark", ink="ink", flip_ink="accent", top=770):
    """One giant word (a question) that slams in, then flips to the other background and colour on the next beat with a wobble."""
    u = uid + "_"
    v.scene(uid, at, end, bg, f'<div class="stack" style="top:{top}px"><div class="line">{v.wd(f"{u}w", word, 330, ink, True, maxw=940)}</div></div>')
    v.bg_at(flip_at, flip_bg)
    js = f"""// question {uid}
slam('#{u}w',{at},1.7,0.1); kick({at},18,0); flash({at},0.4,0.1);
tl.set('#{u}w',{{color:'{v.color(ink)}'}},0);
tl.set('#{u}w',{{color:'{v.color(flip_ink)}'}},{flip_at});
tl.fromTo('#{u}w',{{scale:1}},{{scale:1.05,duration:{round(flip_at - at - 0.03, 3)},ease:'none'}},{round(at + 0.1, 3)});
tl.fromTo('#{u}w',{{rotation:-3,scale:1.12}},{{rotation:0,scale:1,duration:0.28,ease:'elastic.out(1,0.45)'}},{flip_at});
kick({flip_at},16,1);
"""
    v.js(js)
    v.ev(at, "slam", 2, label=word, sound="hit_m")
    v.ev(flip_at, "cut", 2, label="question flips", sound="wrong")
