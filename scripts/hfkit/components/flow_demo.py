from __future__ import annotations

from ..core import component, tpl
from ._util import UI_CSS, scoped

# Positions. `legacy` reproduces the first shipped Veyrox video; `safe` keeps every readable element inside the Reels/TikTok safe zones
# (nothing in the top 12 % or the bottom 22 % of a 1080x1920 frame) and is what new videos get.
LAYOUTS = {
    "legacy": dict(head_top=150, head_size=112, chip_fs=76, chat=(455, 470), conn_top=925, conn_h=85, crm=(1010, 430), steps_top=1498, cap_top=1560, user_top=130, ai_top=270, typ_top=290),
    "safe": dict(head_top=225, head_size=92, chip_fs=64, chat=(452, 370), conn_top=822, conn_h=50, crm=(872, 420), steps_top=1312, cap_top=1338, user_top=108, ai_top=232, typ_top=250),
}

CSS = """
.head{position:absolute;left:0;width:@W@px;display:flex;flex-direction:column;align-items:center;gap:6px}
.chip{display:block;direction:ltr;font-weight:800;color:@DARK@;background:@ACCENT2@;border-radius:60px;padding:6px 40px 10px;margin-top:6px;font-family:'@FONT@',sans-serif}
.sweep{position:absolute;left:-700px;top:120px;width:560px;height:360px;background:linear-gradient(90deg,rgba(25,182,255,0),rgba(120,230,255,.9),rgba(25,182,255,0));filter:blur(18px);transform:skewX(-14deg);opacity:0}
.ch-h,.cr-h{position:absolute;left:34px;right:34px;top:26px;height:70px;display:flex;align-items:center;gap:20px;font-size:40px;font-weight:700;color:@WHITE@}
.live{margin-right:auto;direction:ltr;font-size:28px;font-weight:800;color:@DARK@;background:@ACCENT2@;border-radius:30px;padding:2px 16px}
.pill{margin-right:auto;direction:ltr;font-size:30px;font-weight:800;color:@DARK@;background:@ACCENT2@;border-radius:30px;padding:2px 20px}
.bub.user,.bub.ai{position:absolute;display:flex;align-items:center;gap:16px;border-radius:34px;padding:0 34px;height:100px;font-size:42px;font-weight:600;color:@WHITE@;white-space:nowrap}
.bub.user{right:34px;background:rgba(25,182,255,.28);border:3px solid rgba(25,182,255,.7)}
.bub.ai{left:34px;background:rgba(45,235,208,.16);border:3px solid @ACCENT2@}
.conn{position:absolute;left:538px;width:6px;background:linear-gradient(@ACCENT2@,@ACCENT@);box-shadow:0 0 24px 6px rgba(45,235,208,.5);transform-origin:50% 0}
.pk{position:absolute;left:-9px;top:-12px;width:24px;height:24px;border-radius:50%;background:@WHITE@;box-shadow:0 0 24px 8px rgba(242,251,255,.8)}
.cols{position:absolute;left:34px;right:34px;top:116px;bottom:34px;display:flex;flex-direction:row;gap:18px}
.col{flex:1;border-radius:26px;background:rgba(4,20,28,.55);border:2px dashed rgba(25,182,255,.55);display:flex;justify-content:center;padding-top:16px;font-size:34px;font-weight:700;color:rgba(242,251,255,.85)}
.col.won{border-color:@ACCENT2@;background:rgba(45,235,208,.10)}
.lead{position:absolute;right:56px;top:226px;width:230px;height:104px;border-radius:26px;background:@ACCENT@;display:flex;align-items:center;gap:14px;padding:0 20px;font-size:38px;font-weight:800;color:@DARK@;box-shadow:0 0 40px rgba(25,182,255,.6)}
.lead .av{background:@DARK@;width:44px;height:44px}
.cap{position:absolute;left:0;width:@W@px;height:200px}
.capw{position:absolute;left:0;top:0;width:@W@px;display:flex;justify-content:center;opacity:0}
.steps{position:absolute;left:0;width:@W@px;display:flex;justify-content:center;gap:22px}
.steps i{display:block;width:22px;height:22px;border-radius:50%;border:4px solid rgba(25,182,255,.55);background:transparent}
.typing{position:absolute;left:34px;display:flex;gap:12px;padding:20px 28px;border-radius:34px;border:3px solid @ACCENT2@;background:rgba(45,235,208,.16);opacity:0}
.typing i{display:block;width:18px;height:18px;border-radius:50%;background:@ACCENT2@}
.lead .auto{position:absolute;right:-20px;top:116px;display:flex;align-items:center;gap:10px;white-space:nowrap;border-radius:30px;padding:8px 20px;background:rgba(45,235,208,.18);border:3px solid @ACCENT2@;font-size:30px;font-weight:700;color:@WHITE@;opacity:0}
.lead .auto .spark{width:26px;height:26px}
"""


def _key(at, end, p):
    beat = p.get("beat") or 0.5
    return [at + 2.6 * beat, at + 5 * beat, at + 8.5 * beat, at + 12 * beat, at + 14.5 * beat]


@component("flow_demo", key=_key)
def flow_demo(v, uid, at, end, bg="dark", *, beat=None, drop=True, heading="ذكاء اصطناعي", chip="+ CRM", customer="عميل جديد",
              user_msg="ممكن أعرف الأسعار؟", ai_msg="أكيد! هبعتلك التفاصيل دلوقتي", crm_title="خط المبيعات", crm_badge="CRM",
              stages=("جديد", "متابعة", "تم البيع"), lead="أحمد", auto_text="متابعة تلقائية",
              captions=("عميل بيسأل", "الـ AI بيرد فورًا", "بيتسجل في الـ CRM", "ويتابعه أوتوماتيك", "شغلك بيمشي لوحده")):
    """A four-step process demo, each step with its own caption and a progress dot: (1) a customer writes in a chat card, (2) typing dots then an
    instant AI answer, (3) the answer travels into a pipeline card where a lead appears, (4) the lead moves stage by stage with an automatic
    follow-up chip, ending on a check. Needs about 16 beats (8 s). Built for 'AI + CRM'; change every text with the parameters."""
    u = uid + "_"
    beat = beat or v.grid.period
    D = lambda k: round(at + k * beat, 3)
    L = LAYOUTS["legacy" if v.legacy else "safe"]
    v.css("ui", UI_CSS)
    v.css(f"flow:{uid}", scoped(uid, CSS + f"""
.chip{{font-size:{L['chip_fs']}px}}
.bub.user{{top:{L['user_top']}px}}.bub.ai{{top:{L['ai_top']}px}}.typing{{top:{L['typ_top']}px}}
.conn{{top:{L['conn_top']}px;height:{L['conn_h']}px}}
.steps{{top:{L['steps_top']}px}}.cap{{top:{L['cap_top']}px}}
"""))
    cx, cw = 110, 860
    ct, ch = L["chat"]
    rt, rh = L["crm"]
    cap_ids = ""
    cap_cols = ["white", "accent2", "white", "accent2", "accent"]
    for i, c in enumerate(captions):
        cap_ids += f'<div class="capw" id="{u}cap{i + 1}">{v.wd(f"{u}k{i + 1}", c, 100, cap_cols[i], i == 4)}</div>'
    html = f"""
  <div class="glow"></div>
  <div class="head" style="top:{L['head_top']}px">{v.wd(f"{u}r0", heading, L['head_size'], "accent", False)}<span class="chip" id="{u}rchip">{chip}</span></div>
  <i class="sweep" id="{u}sweep"></i>
  <div class="glass" id="{u}chat" style="left:{cx}px;top:{ct}px;width:{cw}px;height:{ch}px">
    <div class="ch-h"><i class="av"></i><span class="ar">{customer}</span><span class="live">LIVE</span></div>
    <div class="bub user" id="{u}bu"><span class="ar">{user_msg}</span></div>
    <div class="typing" id="{u}typ"><i></i><i></i><i></i></div>
    <div class="bub ai" id="{u}ba"><i class="spark"></i><span class="ar">{ai_msg}</span></div>
  </div>
  <i class="conn" id="{u}conn"><i class="pk" id="{u}pk"></i></i>
  <div class="glass" id="{u}crm" style="left:{cx}px;top:{rt}px;width:{cw}px;height:{rh}px">
    <div class="cr-h"><span class="ar">{crm_title}</span><span class="pill">{crm_badge}</span></div>
    <div class="cols"><div class="col"><span class="ar">{stages[0]}</span></div><div class="col"><span class="ar">{stages[1]}</span></div><div class="col won"><span class="ar">{stages[2]}</span></div></div>
    <div class="lead" id="{u}lead"><i class="av"></i><span class="ar">{lead}</span><i class="tick" id="{u}tick"></i>
      <div class="auto" id="{u}auto"><i class="spark"></i><span class="ar">{auto_text}</span></div></div>
  </div>
  <div class="steps" id="{u}steps"><i id="{u}st1"></i><i id="{u}st2"></i><i id="{u}st3"></i><i id="{u}st4"></i></div>
  <div class="cap">{cap_ids}</div>"""
    v.scene(uid, at, end, bg, html)
    js = tpl("""// flow demo $UID$
$OPEN$
slam('#$U$r0',$D0$,1.5,0.1);
tl.fromTo('#$U$sweep',{x:0,opacity:1},{x:1900,opacity:1,duration:0.45,ease:'power2.inOut'},$D0$);
tl.fromTo('#$U$rchip',{scale:0,opacity:0},{scale:1,opacity:1,duration:0.2,ease:'back.out(3)'},$D1$);
tl.set('#$U$chat',{opacity:0},0); tl.set('#$U$crm',{opacity:0},0); tl.set('#$U$steps',{opacity:1},0);
tl.fromTo('#$U$chat',{y:60,opacity:0,scale:0.92},{y:0,opacity:1,scale:1,duration:0.3,ease:'power3.out'},$D1$);
tl.set('#$U$bu',{opacity:0},0); tl.set('#$U$ba',{opacity:0},0); tl.set('#$U$typ',{opacity:0},0);
tl.fromTo('#$U$bu',{x:80,opacity:0},{x:0,opacity:1,duration:0.24,ease:'power3.out'},$D2$);
tl.fromTo('#$U$typ',{opacity:0,y:10},{opacity:1,y:0,duration:0.12},$D3$);
[0,1,2].forEach(i => tl.fromTo('#$U$typ i:nth-child('+(i+1)+')',{scale:0.6,opacity:0.5},{scale:1.2,opacity:1,duration:0.14,yoyo:true,repeat:1},$D3$+i*0.17));
tl.fromTo('#$U$typ',{opacity:1},{opacity:0,duration:0.06},$D4$-0.02);
tl.fromTo('#$U$ba',{x:-80,opacity:0},{x:0,opacity:1,duration:0.24,ease:'power3.out'},$D4$);
tl.fromTo('#$U$chat',{borderColor:'rgba(25,182,255,.7)'},{borderColor:'#2DEBD0',duration:0.2},$D4$);
tl.set('#$U$conn',{scaleY:0,opacity:1},0);
tl.fromTo('#$U$conn',{scaleY:0},{scaleY:1,duration:0.4,ease:'power2.out'},$D6$);
tl.set('#$U$pk',{y:0,opacity:0},0);
tl.fromTo('#$U$pk',{y:0,opacity:1},{y:$PK$,opacity:1,duration:0.3,ease:'none'},$D6$+0.05);
tl.fromTo('#$U$chat',{opacity:1},{opacity:0.45,duration:0.35},$D6$+0.4);
tl.fromTo('#$U$crm',{y:60,opacity:0,scale:0.92},{y:0,opacity:1,scale:1,duration:0.3,ease:'power3.out'},$D7$);
tl.set('#$U$lead',{x:0,scale:0,opacity:0},0);
tl.fromTo('#$U$lead',{scale:0,opacity:0},{scale:1,opacity:1,duration:0.24,ease:'back.out(3)'},$D7$+0.28);
tl.fromTo('#$U$lead',{x:0},{x:-268,duration:0.3,ease:'power3.out'},$D10$);
tl.set('#$U$auto',{opacity:0,scale:0.7},0);
tl.fromTo('#$U$auto',{opacity:0,scale:0.7},{opacity:1,scale:1,duration:0.2,ease:'back.out(3)'},$D11$);
tl.fromTo('#$U$auto',{opacity:1},{opacity:0,duration:0.12},$D13$-0.08);
tl.fromTo('#$U$lead',{x:-268},{x:-536,duration:0.3,ease:'power3.out'},$D13$);
tl.set('#$U$tick',{scale:0},0);
tl.fromTo('#$U$tick',{scale:0},{scale:1,duration:0.26,ease:'back.out(4)'},$D13$+0.3);
tl.fromTo('#$U$crm',{borderColor:'rgba(25,182,255,.7)'},{borderColor:'#2DEBD0',duration:0.2},$D13$+0.3);
tl.fromTo('#$U$chat',{opacity:0.45},{opacity:0.7,duration:0.3},$D13$);
[[$D2$,$D4$],[$D4$,$D7$],[$D7$,$D10$],[$D10$,$D13$],[$D13$,$END$]].forEach(([a,b],i) => {
  const id = '#$U$cap'+(i+1);
  tl.set(id,{opacity:0},0);
  tl.fromTo(id,{opacity:0,y:30,scale:1.18},{opacity:1,y:0,scale:1,duration:0.16,ease:'power4.out'},a);
  if (i<4) tl.fromTo(id,{opacity:1},{opacity:0,duration:0.08},b-0.08);
});
kick($D13$,10,2);
tl.fromTo('#$U$cap5',{scale:1},{scale:1.04,duration:$CAP5$,ease:'none'},$D13$+0.18);
[1,2,3,4].forEach(i => { tl.set('#$U$st'+i,{backgroundColor:'rgba(25,182,255,0)',borderColor:'rgba(25,182,255,.55)',scale:1},0); });
[[1,$D2$],[2,$D4$],[3,$D7$],[4,$D10$]].forEach(([i,t]) => {
  tl.fromTo('#$U$st'+i,{backgroundColor:'rgba(25,182,255,0)',scale:1},{backgroundColor:'#19B6FF',borderColor:'#19B6FF',scale:1.35,duration:0.16,ease:'back.out(3)'},t);
  tl.fromTo('#$U$st'+i,{backgroundColor:'#19B6FF'},{backgroundColor:'#2DEBD0',borderColor:'#2DEBD0',scale:1,duration:0.2},t+1.2);
});
""", UID=uid, U=u, END=end, CAP5=round(end - D(13) - 0.2, 3), PK=L["conn_h"] - 5,
              OPEN="flash(%s,0.95,0.14); kick(%s,20,0);" % (at, at) if drop else "flash(%s,0.5,0.1);" % at,
              **{f"D{k}": D(k) for k in (0, 1, 2, 3, 4, 6, 7, 10, 11, 13)})
    v.js(js)
    v.ev(at, "drop" if drop else "transition", 3 if drop else 2, label="reveal", sound="drop" if drop else "whoosh_m")
    v.ev(D(1), "pop", 2, label="chat card", sound="card_in")
    v.ev(D(2), "pop", 2, label="customer message", sound="message_in")
    for i, dt in enumerate((0.0, 0.17, 0.34)):
        v.ev(D(3) + dt, "pop", 1, label="typing dot", sound="typing_dot", note=i)
    v.ev(D(4), "notify", 2, label="AI reply", sound="ai_reply")
    v.ev(D(6), "click", 2, label="send to CRM", sound="connect")
    v.ev(D(7), "pop", 2, label="CRM card", sound="card_in")
    v.ev(D(7) + 0.28, "pop", 2, label="lead appears", sound="bubble_note", note=4)
    v.ev(D(10), "click", 2, label="lead moves to follow-up", sound="stage_move", note=1)
    v.ev(D(11), "notify", 1, label="auto follow-up chip", sound="ping", note=3)
    v.ev(D(13), "click", 2, label="lead moves to won", sound="stage_move", note=3)
    v.ev(D(13) + 0.3, "notify", 3, label="won", sound="won")
