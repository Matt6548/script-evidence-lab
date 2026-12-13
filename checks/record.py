"""Record a working read-only tour. Requires Playwright Chromium and FFmpeg."""

import os
import subprocess
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright


def record(folder):
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.getenv("CHROMIUM") or None)
        size = {"width": 1440, "height": 900}
        t = b.new_page(viewport=size, record_video_dir=folder, record_video_size=size)
        t.set_default_timeout(6000)
        errors = []
        t.on("pageerror", lambda e: errors.append(str(e)))
        # The capture does not include an OS cursor. Indicate real pointer movement.
        t.add_init_script("""addEventListener('DOMContentLoaded',()=>{
          const dot=document.createElement('span');
          document.body.appendChild(dot);
          Object.assign(dot.style,{position:'fixed',width:'20px',height:'20px',top:'-30px',left:'-30px',
            zIndex:9999,pointerEvents:'none',borderRadius:'50%',background:'#dd842778',
            border:'2px solid #fff',boxShadow:'0 0 0 1px #643515'});
          addEventListener('pointermove',e=>{dot.style.left=e.clientX-10+'px';dot.style.top=e.clientY-10+'px'});
        })""")

        def pause(seconds):
            t.wait_for_timeout(seconds * 1000)

        def press(selector, index=0):
            target = t.locator(selector).nth(index)
            target.scroll_into_view_if_needed()
            box = target.bounding_box()
            t.mouse.move(
                box["x"] + box["width"] / 2, box["y"] + box["height"] / 2, steps=15
            )
            pause(0.35)
            target.click()
            pause(0.25)

        def down():
            t.evaluate(
                "window.scrollTo({top:document.body.scrollHeight,behavior:'smooth'})"
            )
            pause(0.8)

        t.goto("http://127.0.0.1:8896/visit/en/")
        pause(3.5)
        press(".lead .btn")
        pause(3)
        t.locator("#zoom").focus()
        for direction in ["Right", "Left"]:
            for _ in range(6):
                t.keyboard.press("Arrow" + direction)
                pause(0.12)
            pause(0.8)
        press(".picks a", 1)
        pause(2)
        press(".picks a", 0)
        pause(1.5)
        press("#show")
        pause(3.5)
        press(".rank", 1)
        pause(2)
        down()
        pause(3.5)
        press(".interpret a")
        pause(3.5)
        press("summary")
        down()
        pause(3)
        press(".panel .btn")
        pause(3)
        press(".lesson button", 1)
        pause(3)
        press(".lesson .btn")
        pause(3)
        press("#show")
        pause(3)
        press(".rank", 1)
        down()
        pause(3.5)
        press(".bottom a")
        pause(2)
        press("#show")
        pause(3.5)
        press(".languages a", 1)
        press("#show")
        pause(3)
        press(".languages a", 2)
        press(".brand")
        pause(3)
        dest = t.video.path()
        t.close()
        b.close()
        if errors:
            raise RuntimeError(errors)
        return dest


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        clip = record(folder)
        subprocess.run(
            [
                "ffmpeg",
                "-nostdin",
                "-v",
                "error",
                "-y",
                "-i",
                str(clip),
                "-an",
                "-c:v",
                "libx264",
                "-crf",
                "20",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                str(Path("docs/v3/tour.mp4")),
            ],
            check=True,
        )
