"""Makes demo/fivefold_demo.mp4: Chrome clicks through the site and a Windows voice reads the script.

Start the site first (python run.py app). Then: python tools/make_demo.py
Needs Chrome, ffmpeg and Windows. It uses an empty Chrome profile and works offline.
"""
import asyncio, base64, json, subprocess, sys, tempfile, time, urllib.request, wave
from pathlib import Path

import websockets

SITE, PORT = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8700", 9333
OUT = Path(__file__).resolve().parents[1] / "demo" / "fivefold_demo.mp4"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

# (what happens on the page, what the voice says, texts that must be on the screen at that moment because the voice says them)
# "lack" is spelled this way so that the voice says "lakh" correctly.
SCENES = [
    ("await point('h1')", "Most people buy shares on a tip. They do not know how many to buy, when to get out, or how much they can lose. Fivefold gives a clear order for ten large Indian stocks, every day.", []),
    ("await click('[data-open=BHARTIARTL]'); await wait(900); await point('.act')", "Take Bharti Airtel. Buy 5 shares, at about 1940 rupees.", ["Buy 5 shares", "₹1,940.00"]),
    ("await point('.lose')", "Stop loss, 1870. Target, 2079. Hold till about the 7th of January. With one lack rupees: if it falls to the stop loss, I lose 349 rupees. I then sell 3 of 5 shares. The other 2 can still lose more. At the target, I make 698.",
     ["₹1,870", "₹2,079", "about 7 Jan", "1,00,000", "₹349", "You then sell 3 of 5 shares. The other 2 can still lose more.", "₹698"]),
    ("await see(heading('Why'))", "Why? The long term trend is up, and the price has come down a little. It also tells me what to watch out for.", ["Long-term trend is up", "come down a little", "Watch out for"]),
    ("await see(document.querySelector('[data-dev]')); await click('[data-dev]'); await wait(1800); await see(heading('How this order'))", "Every stock starts with 9 percent. Then five agents vote. Trend, Dip, Strength, Delivery, and Volatility. Here, Trend and Dip vote yes, one percent each. Together, 11 percent of one lack, so 5 shares. Each agent is a fixed rule.",
     ["5 agents", "9%", "+1%", "11%", "₹1,00,000", "5 shares"]),
    ("await see(heading('Unseen test'))", "We froze the rules. Then we ran them once, on ten other stocks. They made 8.7 percent, with a largest fall of 13.7. Keeping those stocks made 26.1, with a fall of 16.9. So here, it earned less and fell less.", ["+8.7%", "13.7%", "+26.1%", "16.9%"]),
    ("await see(heading('Did each agent'))", "We also switched off each agent, one by one. Only Volatility helped every time, a little.", ["Volatility agent", "+1.4", "+1.6", "+0.2"]),
    ("await see(document.querySelector('[data-dev]')); await click('[data-do=bought]'); await wait(900); await click('dialog .main-button'); await wait(900); await click('a[href=\"#/mine\"]'); await wait(500)", "I bought it. My stocks shows my safety limit. If I lose 12 percent of my capital, it tells me to stop buying. And this is my goal for the month.", ["12% of your capital", "Target for this month"]),
    # The Telegram part is recorded by hand and goes in here, before the last line.
    ("await click('a[href=\"#/how\"]'); await wait(700); await see(heading('What it did'))", "Our aim is steady profits and smaller falls, not crazy profits. The falls were smaller in 3 of 4 tests. That is Fivefold. Thank you.", ["smaller in 3 of 4 tests"]),
]
HELPERS = """
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const heading = (text) => [...document.querySelectorAll('main h2, main h3')].find((h) => h.textContent.startsWith(text));
const dot = document.createElement('div'); dot.popover = 'manual';
dot.style.cssText = 'position:fixed;inset:auto;margin:0;padding:0;overflow:visible;left:700px;top:500px;width:26px;height:26px;border:2px solid #fff;border-radius:50%;background:#4f8cffaa;pointer-events:none;transition:left .7s ease,top .7s ease,transform .15s';
document.body.append(dot); dot.showPopover();
const point = async (target, up = 0) => { const e = typeof target === 'string' ? document.querySelector(target) : target; dot.hidePopover(); dot.showPopover();
  const b = e.getBoundingClientRect(); await wait(30); dot.style.left = b.left + Math.min(b.width / 2, 420) - 13 + 'px'; dot.style.top = b.top + b.height / 2 + up - 13 + 'px'; await wait(750); return e; };
const click = async (target) => { const e = await point(target); dot.style.transform = 'scale(.6)'; await wait(160); dot.style.transform = ''; e.click(); };
const onScreen = () => [...document.querySelectorAll('header *, main *')].filter((e) => { const b = e.getBoundingClientRect(); return b.height && b.top >= 0 && b.bottom <= innerHeight - 40; })
  .map((e) => e.value ?? (e.querySelector('p, div, table, section, li') ? '' : e.textContent)).join(' | ');
const see = async (e) => { e.scrollIntoView({ behavior: 'smooth', block: e.dataset.dev === undefined ? 'start' : 'center' }); await wait(900); };
"""


def speak(folder):
    """One wav file for each line, with a voice that is part of Windows."""
    lines = folder / "lines.json"
    lines.write_text(json.dumps([text for _, text, _ in SCENES]), encoding="utf-8")
    subprocess.run(["powershell", "-NoProfile", "-Command", f"""
        Add-Type -AssemblyName System.Speech; $v = New-Object System.Speech.Synthesis.SpeechSynthesizer
        $v.SelectVoice('Microsoft Zira Desktop'); $v.Rate = 1; $n = 0
        foreach ($t in (Get-Content '{lines}' -Raw | ConvertFrom-Json)) {{ $v.SetOutputToWaveFile("{folder}\\$n.wav"); $v.Speak($t); $n++ }}
        $v.Dispose()"""], check=True)
    lengths = []
    for n in range(len(SCENES)):
        with wave.open(str(folder / f"{n}.wav")) as sound:
            lengths.append(sound.getnframes() / sound.getframerate())
    return lengths


async def film(folder, lengths):
    """Plays the scenes and takes pictures all the time. Returns the pictures and the start of each line."""
    pages = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json"))
    async with websockets.connect(next(p for p in pages if p["type"] == "page")["webSocketDebuggerUrl"], max_size=None) as link:
        waiting, number = {}, 0

        async def listen():
            async for text in link:
                reply = json.loads(text)
                if reply.get("id") in waiting:
                    waiting.pop(reply["id"]).set_result(reply)

        async def call(method, **values):
            nonlocal number
            number += 1
            waiting[number] = done = asyncio.get_running_loop().create_future()
            await link.send(json.dumps({"id": number, "method": method, "params": values}))
            reply = await asyncio.wait_for(done, 60)
            if "error" in reply or "exceptionDetails" in reply.get("result", {}):
                raise RuntimeError(json.dumps(reply)[:600])
            return reply["result"]

        async def run(code):
            return (await call("Runtime.evaluate", expression=f"(async () => {{ {code} }})()", awaitPromise=True, returnByValue=True))["result"].get("value")

        listener = asyncio.create_task(listen())
        await call("Emulation.setDeviceMetricsOverride", width=1536, height=864, deviceScaleFactor=1.25, mobile=False)
        await call("Page.navigate", url=SITE)
        await asyncio.sleep(2)
        await run("localStorage.clear(); localStorage.setItem('theme', 'dark'); location.reload()")
        await asyncio.sleep(3)
        await call("Runtime.evaluate", expression=HELPERS)
        frames, starts, filming = [], [], True

        async def camera():
            while filming:
                at = time.monotonic()
                picture = await call("Page.captureScreenshot", format="jpeg", quality=92)
                path = folder / f"f{len(frames):05}.jpg"
                path.write_bytes(base64.b64decode(picture["data"]))
                frames.append((at, path))
                await asyncio.sleep(max(0, 1 / 20 - (time.monotonic() - at)))

        shooting = asyncio.create_task(camera())
        for n, (action, _, must_show) in enumerate(SCENES):
            starts.append(time.monotonic() + 0.3)
            await run(action)
            seen = await run("return onScreen()")
            missing = [words for words in must_show if words not in seen]
            if missing:
                raise SystemExit(f"Line {n + 1}: the screen does not show {missing}. Update SCENES.")
            print(f"Line {n + 1}: all {len(must_show)} spoken facts are on the screen")
            await asyncio.sleep(max(0, starts[-1] + lengths[n] + 0.35 - time.monotonic()))
        await asyncio.sleep(0.8)
        filming = False
        await shooting
        listener.cancel()
        return frames, starts


def join(folder, frames, starts):
    begin = frames[0][0]
    rows = [f"file '{path.as_posix()}'\nduration {after - at:.4f}" for (at, path), (after, _) in zip(frames, frames[1:])]
    (folder / "frames.txt").write_text("\n".join(rows + [f"file '{frames[-1][1].as_posix()}'"]))
    sounds = [part for n in range(len(starts)) for part in ("-i", str(folder / f"{n}.wav"))]
    delays = ";".join(f"[{n + 1}]adelay={int((at - begin) * 1000)}:all=1[a{n}]" for n, at in enumerate(starts))
    mix = "".join(f"[a{n}]" for n in range(len(starts))) + f"amix={len(starts)}:normalize=0,loudnorm=I=-16:TP=-1.5,aresample=48000[a]"
    OUT.parent.mkdir(exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(folder / "frames.txt"), *sounds, "-filter_complex", f"{delays};{mix}",
                    "-map", "0:v", "-map", "[a]", "-r", "30", "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(OUT)], check=True)


def main():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as name:
        folder = Path(name)
        lengths = speak(folder)
        chrome = subprocess.Popen([CHROME, "--headless=new", f"--remote-debugging-port={PORT}", f"--user-data-dir={folder / 'profile'}", "--no-first-run", "--hide-scrollbars", "about:blank"],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            time.sleep(3)
            frames, starts = asyncio.run(film(folder, lengths))
        finally:
            chrome.terminate()
            chrome.wait(10)
        join(folder, frames, starts)
        print(f"Wrote {OUT}: {frames[-1][0] - frames[0][0]:.0f} seconds, {len(frames)} pictures")
        print("Lines start at", [round(at - frames[0][0], 1) for at in starts])


if __name__ == "__main__":
    main()
