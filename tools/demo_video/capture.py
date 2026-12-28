import asyncio,base64,json,subprocess,tempfile,urllib.request,websockets,sys
sys.stdout.reconfigure(encoding='utf-8')
PORT,SITE=9335,"http://localhost:8710"; W,H,S=1536,864,2.5
OWN="localStorage.setItem('fivefold',JSON.stringify({money:100000,holdings:{BHARTIARTL:{shares:5,paid:1940,since:'2026-12-28'}},booked:{}}));"
# name, address, script before the picture, names of places on the page
V="const q=(s)=>document.querySelector(s), w=(ms)=>new Promise(r=>setTimeout(r,ms));"
AG={**{f"agent{i}":f"[data-agent='{i}']" for i in range(5)},"signals":".signals","verdict":".verdict","detail":".agent-detail","map":".fold-map","chain":".chain","head":".tab-head","share":".verdict .share","sum":".verdict .sum","tabs":".tabs","menu":".rail nav .inside"}
STATES=[
("today","#/","",{"head":".today-head","counts":".counts","list":".stock-list","rows":"[data-row]","row":"[data-row=BHARTIARTL]","preview":".preview-in","capital":".money"}),
("today_pick","#/","q('[data-pick=BHARTIARTL]').click();await w(1200);",{"row":"[data-row=BHARTIARTL]","preview":".preview-in","open":".preview-links a","outcomes":".preview-in .outcomes"}),
("stock","#/stock/BHARTIARTL","",{"title":".quote","ticket":".ticket,.deal > :last-child","act":".act","lose":".lose","make":".make","outcomes":".outcomes","chart":".chart-panel","points":".points","good":".good","watch":".watch","rows":".rows","capital":".money","bought":"[data-do=bought]","dev":"[data-dev]"}),
("dialog","#/stock/BHARTIARTL","q('[data-do=bought]').click();await w(600);document.activeElement.blur();",{"dialog":"dialog","save":"dialog .main-button"}),
("mine","#/mine",OWN+"location.reload();",{"limits":".limits","safety":".limits section","target":".limits section:nth-child(2)","value":".page > .panel, .worth","table":".own","menu":".rail nav a[aria-current]"}),
("telegram","#/telegram","localStorage.removeItem('fivefold');location.reload();",{"phone":".phone","chips":".try","sbi":"[data-say=SBIN]","when":".schedule"}),
("telegram_sbi","#/telegram","q('[data-say=SBIN]').click();await w(500);",{"phone":".phone","sbi":"[data-say=SBIN]"}),
*[(f"agents{i}","#/developer/decision/BHARTIARTL",f"await w(1000);q('[data-agent=\"{i}\"]').click();await w(500);document.activeElement.blur();",AG) for i in range(5)],
("lab","#/developer/lab","await w(1500);",{"stop":"input[value=stop] ~ i","stoprow":"input[value=stop]","agents":".bench form","result":".result","return":"[data-key=return]","fall":"[data-key='fall']","big":".big","growth":".growth"}),
("lab_off","#/developer/lab","await w(1000);q('input[value=stop]').click();await w(3500);document.activeElement.blur();",{"return":"[data-key=return]","fall":"[data-key='fall']","big":".big","growth":".growth","result":".result"}),
("past","#/developer/past","await w(1500);",{"figures":".figures","own":".figures div:nth-child(1)","keep":".figures div:nth-child(2)","fall1":".figures div:nth-child(3)","fall2":".figures div:nth-child(4)","growth":".growth","head":".tab-head","helped":".pair:last-of-type"}),
("past_empty","#/developer/past","await w(1500);document.querySelectorAll('.growth svg path, .growth svg polyline').forEach(e=>e.style.opacity=0);",{"growth":".growth"}),
("unseen","#/developer/unseen","await w(1500);",{"bars":".pair.tight","return":".pair.tight > div:nth-child(1)","fall":".pair.tight > div:nth-child(2)","checks":".checks-box","met":".met","head":".tab-head"}),
]
async def main():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        c=subprocess.Popen([r"C:\Program Files\Google\Chrome\Application\chrome.exe","--headless=new",f"--remote-debugging-port={PORT}",f"--user-data-dir={d}","--no-first-run","--hide-scrollbars","about:blank"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            await asyncio.sleep(3); p=json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json"))
            async with websockets.connect(next(x for x in p if x["type"]=="page")["webSocketDebuggerUrl"],max_size=None) as ws:
                n=0
                async def call(m,**k):
                    nonlocal n; n+=1; me=n; await ws.send(json.dumps({"id":me,"method":m,"params":k}))
                    while True:
                        r=json.loads(await ws.recv())
                        if r.get("id")==me: return r.get("result",r)
                async def run(c):
                    r=await call("Runtime.evaluate",expression=f"(async()=>{{{V}{c}}})()",awaitPromise=True,returnByValue=True)
                    if "exceptionDetails" in r: print("  !",json.dumps(r)[:300])
                    return r.get("result",{}).get("value")
                size=lambda h,s=S: call("Emulation.setDeviceMetricsOverride",width=W,height=h,deviceScaleFactor=s,mobile=False)
                await size(H); await call("Page.navigate",url=SITE); await asyncio.sleep(2)
                await run("localStorage.clear();localStorage.setItem('theme','dark');location.reload()"); await asyncio.sleep(2.5)
                places={}
                for name,go,js,sel in STATES:
                    await size(H); await run(f"location.hash='#/how'"); await asyncio.sleep(.4); await run(f"location.hash='{go}'"); await asyncio.sleep(1.6)
                    if name!="dialog":
                        h=await run("return Math.ceil(q('main').getBoundingClientRect().bottom+scrollY)"); 
                    if js: await run(js); await asyncio.sleep(2.2 if 'reload' in js else .3)
                    h=H if name=="dialog" else min(2600,max(H,int(await run("return Math.ceil(q('main').getBoundingClientRect().bottom+scrollY)") or H)))
                    await size(h); await asyncio.sleep(.9)
                    if name=="past_empty": await run("document.querySelectorAll('.growth svg path, .growth svg polyline').forEach(e=>e.style.opacity=0)")
                    r=await call("Page.captureScreenshot",format="png"); open(f"shots/{name}.png","wb").write(base64.b64decode(r["data"]))
                    places[name]={"h":h,**(await run("return Object.fromEntries(Object.entries("+json.dumps(sel)+").map(([k,s])=>{const e=[...document.querySelectorAll(s)].at(k==='ticket'?-1:0);if(!e)return [k,null];const b=e.getBoundingClientRect();return [k,[b.x,b.y,b.width,b.height].map(Math.round)]}))"))}
                    print(name,places[name])
                json.dump(places,open("shots/places.json","w"))
        finally: c.terminate()
asyncio.run(main())
