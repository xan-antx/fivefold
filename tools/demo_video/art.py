"""Draws subtitles, the opening and the closing as pictures with a clear background, in the font of the website."""
import asyncio,base64,json,subprocess,tempfile,urllib.request,websockets
from pathlib import Path
from script import LINES
FONT=base64.b64encode(Path("art/manrope.woff2").read_bytes()).decode()
LOGO='<svg viewBox="7 6 19 20" width="{w}" height="{w}" fill="#5eead4"><path d="M8 7h5v5.2H8z" opacity=".95"/><path d="M8 13.7h5v5H8z" opacity=".75"/><path d="M8 20.2h5V25H8z" opacity=".5"/><path d="M14.5 7H25l-3.2 5.2h-7.3z"/><path d="M14.5 13.7h7l-3 5h-4z" opacity=".75"/></svg>'
A={}
for id,sub,_ in LINES:
    for i,part in enumerate(sub.split("|")): A[f"sub_{id}_{i}"]=f'<div class="sub">{part.strip()}</div>'
tip=lambda who,text,c:f'<div class="tip"><i style="background:{c}">{who}</i><div><small>Forwarded message</small><p>{text}</p></div></div>'
A.update(tip1=tip("R","Buy this stock now! 🚀","#3b82f6"),tip2=tip("S","My friend doubled his money!","#a855f7"),tip3=tip("K","Trust me, it will go up 📈","#f59e0b"))
for i,t in enumerate(("How many shares?","When do I sell?","What if it falls?")): A[f"ask{i}"]=f'<div class="ask">{t}</div>'
A["logo"]=f'<div class="brand">{LOGO.format(w=150)}<b>Fivefold</b></div>'
A["tag"]='<div class="tag">One clear plan, every day</div>'
for i,(a,b) in enumerate((("SBI","State Bank"),("IC","ICICI Bank"),("BA","Bharti Airtel"),("LT","Larsen & Toubro"),("HD","HDFC Bank"),("HU","Hindustan Unilever"),("IN","Infosys"),("ITC","ITC"),("RI","Reliance"),("TCS","Tata Consultancy"))): A[f"chip{i}"]=f'<div class="chip"><i>{a}</i>{b}</div>'
A["not"]='<div class="big soft">Crazy profits</div>'
A["yes1"]='<div class="big">Steady profits</div>'; A["yes2"]='<div class="big">Smaller falls</div>'
A["aim"]='<div class="aim">OUR AIM</div>'
A["three"]='<div class="three"><span>Largest fall was smaller in</span><b>3 of 4 tests</b><i class="on">✓</i><i class="on">✓</i><i class="on">✓</i><i>–</i></div>'
A["by"]='<div class="by"><b>Anant Agrawal</b><span>Dumroo Hackathon 2026, Problem 1</span><small>Student project for practice. Not investment advice.</small></div>'
STEPS=["Today","One order","Your money","How it decides","Try the rules","The tests"]
for i in range(len(STEPS)): A[f"steps{i}"]='<div class="steps">'+"".join(f'<span class="{"now" if j==i else "done" if j<i else ""}"><i>{j+1}</i>{s}</span>' for j,s in enumerate(STEPS))+"</div>"
CSS="""@font-face{font-family:M;src:url(data:font/woff2;base64,%s) format('woff2');font-weight:200 800}
*{box-sizing:border-box;margin:0}body{background:transparent;width:1920px;font-family:M,'Segoe UI Emoji';color:#f1f5f9;-webkit-font-smoothing:antialiased}#x{display:inline-block;padding:24px}
.sub{font-size:43px;font-weight:700;letter-spacing:-.01em;line-height:1.2;padding:15px 34px 17px;border-radius:18px;background:rgba(4,8,13,.88);box-shadow:0 0 0 1.5px rgba(255,255,255,.1),0 10px 30px rgba(0,0,0,.45);white-space:nowrap}
.tip{display:flex;gap:20px;align-items:center;background:#17212e;border:2px solid #2b3a4d;border-radius:28px;padding:24px 36px 26px 26px;box-shadow:0 18px 50px rgba(0,0,0,.5)}.tip i{width:76px;height:76px;border-radius:50%%;display:grid;place-items:center;font:800 34px M;font-style:normal}.tip small{font-size:22px;color:#a0aec0;font-weight:600}.tip p{font-size:42px;font-weight:700;white-space:nowrap}
.ask{font-size:58px;font-weight:800;letter-spacing:-.02em;padding:22px 44px 26px;border-radius:26px;background:#321a25;color:#ffb3c0;border:3px solid #fb7185;white-space:nowrap}
.brand{display:flex;align-items:center;gap:34px;font-size:150px;font-weight:800;letter-spacing:-.045em;line-height:1}.tag{font-size:52px;font-weight:600;color:#a7f3e4;letter-spacing:-.015em;white-space:nowrap}
.chip{display:flex;align-items:center;gap:14px;font-size:28px;font-weight:700;background:#111923;border:2px solid #2b3a4d;border-radius:18px;padding:10px 24px 10px 12px;white-space:nowrap}.chip i{font:800 20px M;color:#5eead4;background:#10292c;border-radius:11px;min-width:54px;height:46px;display:grid;place-items:center;padding:0 8px}
.big{font-size:112px;font-weight:800;letter-spacing:-.04em;line-height:1.05;white-space:nowrap}.soft{color:#a0aec0}.aim{font-size:34px;font-weight:800;letter-spacing:.14em;color:#5eead4}
.three{display:flex;align-items:center;gap:16px;font-size:40px;font-weight:600;color:#cbd5e1;white-space:nowrap}.three b{color:#fff;font-weight:800;margin-right:12px}.three i{width:54px;height:54px;border-radius:50%%;display:grid;place-items:center;font:800 30px M,'Segoe UI Symbol';background:#212d3b;color:#a0aec0}.three i.on{background:#0f3a32;color:#34d399}
.by{display:grid;justify-items:center;gap:8px;font-size:32px;color:#cbd5e1;font-weight:600}.by b{color:#fff;font-size:42px;font-weight:800}.by small{font-size:25px;color:#8b9bb0;margin-top:10px}
.steps{display:flex;gap:10px;background:rgba(6,10,16,.93);border:1.5px solid #212d3b;border-radius:16px;padding:7px}.steps span{display:flex;align-items:center;gap:9px;font-size:21px;font-weight:700;color:#8b9bb0;padding:5px 18px 5px 8px;border-radius:11px;white-space:nowrap}.steps i{font-style:normal;font-size:17px;width:28px;height:28px;border-radius:50%%;display:grid;place-items:center;background:#1a2634}.steps .now{background:#10363a;color:#f1f5f9}.steps .now i{background:#5eead4;color:#06201d}.steps .done{color:#5fb8a9}.steps .done i{background:#10292c;color:#5eead4}
"""%FONT
async def main():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        c=subprocess.Popen([r"C:\Program Files\Google\Chrome\Application\chrome.exe","--headless=new","--remote-debugging-port=9336",f"--user-data-dir={d}","--no-first-run","--hide-scrollbars","about:blank"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            await asyncio.sleep(3); p=json.load(urllib.request.urlopen("http://127.0.0.1:9336/json"))
            async with websockets.connect(next(x for x in p if x["type"]=="page")["webSocketDebuggerUrl"],max_size=None) as ws:
                n=0
                async def call(m,**k):
                    nonlocal n; n+=1; me=n; await ws.send(json.dumps({"id":me,"method":m,"params":k}))
                    while True:
                        r=json.loads(await ws.recv())
                        if r.get("id")==me: return r.get("result",r)
                await call("Emulation.setDeviceMetricsOverride",width=1920,height=600,deviceScaleFactor=1,mobile=False)
                await call("Emulation.setDefaultBackgroundColorOverride",color={"r":0,"g":0,"b":0,"a":0})
                await call("Runtime.evaluate",expression=f"document.head.innerHTML='<style>'+{json.dumps(CSS)}+'</style>';document.body.innerHTML='<div id=x>Ag</div>'")
                await call("Runtime.evaluate",expression="document.fonts.load('700 40px M').then(()=>document.fonts.check('700 40px M'))",awaitPromise=True)
                wide=0
                for name,html in A.items():
                    r=await call("Runtime.evaluate",expression=f"(async()=>{{x.innerHTML={json.dumps(html)};await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));const b=x.getBoundingClientRect();return [b.width,b.height]}})()",awaitPromise=True,returnByValue=True)
                    w,h=r["result"]["value"]
                    if name.startswith("sub"): wide=max(wide,w)
                    r=await call("Page.captureScreenshot",format="png",clip={"x":0,"y":0,"width":w,"height":h,"scale":1}); Path(f"art/{name}.png").write_bytes(base64.b64decode(r["data"]))
                print(len(A),"pictures, widest subtitle",round(wide))
        finally: c.terminate()
asyncio.run(main())
