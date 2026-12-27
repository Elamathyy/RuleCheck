"""Create a short video from actual browser screenshots of the running local app."""
import asyncio
import base64
import io
import json
import os
import subprocess
import tempfile
import urllib.request
from .config import API_URL

async def capture(profile):
    from websockets.asyncio.client import connect
    from PIL import Image
    import imageio_ffmpeg
    chrome = os.getenv("RULECHECK_CHROME", r"C:\Program Files\Google\Chrome\Application\chrome.exe")
    proc = subprocess.Popen([chrome, "--headless=new", "--disable-gpu", "--remote-debugging-port=9227",
                             "--window-size=1280,900", "--user-data-dir=" + profile, API_URL],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
    try:
        for _ in range(60):
            try:
                tabs = json.load(urllib.request.urlopen("http://127.0.0.1:9227/json/list", timeout=2))
                tab = next(t for t in tabs if t.get("type") == "page")
                break
            except (OSError, StopIteration):
                await asyncio.sleep(1)
        else:
            raise RuntimeError("Chrome debugging endpoint unavailable")
        async with connect(tab["webSocketDebuggerUrl"], max_size=30_000_000) as ws:
            seq = 0
            async def call(method, params):
                nonlocal seq
                seq += 1
                ident = seq
                await ws.send(json.dumps({"id": ident, "method": method, "params": params}))
                while True:
                    response = json.loads(await ws.recv())
                    if response.get("id") == ident:
                        if "error" in response:
                            raise RuntimeError(response["error"])
                        return response["result"]
            async def js(expr):
                return await call("Runtime.evaluate", {"expression": expr, "returnByValue": True})
            async def shot():
                data = await call("Page.captureScreenshot", {"format": "png"})
                return Image.open(io.BytesIO(base64.b64decode(data["data"]))).convert("RGB")
            for _ in range(60):
                r = await js("!!document.getElementById('suggestions')?.children.length")
                if r["result"].get("value"):
                    break
                await asyncio.sleep(1)
            await asyncio.sleep(2)
            first = await shot()
            first.save("docs/dashboard.png")
            first.save("demo/dashboard.png")
            await js("document.querySelector('[data-page=library]').click()")
            await asyncio.sleep(1)
            library = await shot()
            await js("""document.querySelector('[data-page=research]').click();
                document.getElementById('entity').value='commercial_bank';
                document.getElementById('entity').dispatchEvent(new Event('change'));
                document.getElementById('question').value='What is the cooling-off period for digital loans?';
                document.getElementById('ask-form').requestSubmit();""")
            for _ in range(600):
                r = await js("!!document.querySelector('.answer-card, #conversation .warning')")
                if r["result"].get("value"):
                    break
                await asyncio.sleep(1)
            await asyncio.sleep(2)
            answer = await shot()
            answer.save("docs/answer.png")
            width, height = first.size
            writer = imageio_ffmpeg.write_frames("demo/walkthrough.mp4", (width, height), fps=24,
                                                codec="libx264", pix_fmt_out="yuv420p")
            writer.send(None)
            for frame in (first, library, answer):
                for _ in range(120):
                    writer.send(frame.tobytes())
            writer.close()
            print("Saved actual dashboard screenshots and a 15-second screenshot walkthrough.")
    finally:
        proc.terminate()
        proc.wait(timeout=20)

def main():
    with tempfile.TemporaryDirectory(prefix="rulecheck-browser-") as profile:
        asyncio.run(capture(profile))

if __name__ == "__main__":
    main()
