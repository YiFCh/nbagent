"""Visual control lab restricted to its own Tk canvas; no global input."""

import argparse
import json
import random
import tkinter as tk
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageGrab, ImageTk


def locate(image):
    # Detect a solid green region and reject ambiguous bounding boxes.
    rgb = image.convert("RGB")
    mask = ImageChops.difference(rgb, Image.new("RGB", rgb.size, "#18795d"))
    r, g, b = mask.split()
    hit = ImageChops.lighter(ImageChops.lighter(r, g), b).point(
        lambda x: 255 if x < 6 else 0
    )
    if not hit.getbbox():
        raise ValueError("no target")
    x, y, u, v = hit.getbbox()
    if (u - x) * (v - y) < 500 or hit.histogram()[255] < 0.75 * (u - x) * (v - y):
        raise ValueError("ambiguous target")
    return ((x + u) // 2, (y + v) // 2)


def demo(report, auto=False, seed=3):
    batch = json.loads(report.read_text(encoding="utf8"))
    tasks = [r["id"] for r in batch["items"] if r.get("flags")]
    if not tasks:
        raise ValueError("没有待核实项")
    rng = random.Random(seed)
    root = tk.Tk()
    root.title("岗位研究 · 本地复核演练")
    canvas = tk.Canvas(root, width=620, height=240, highlightthickness=0, bg="#f5f4ef")
    canvas.pack()

    def capture():
        root.update()
        x, y = canvas.winfo_rootx(), canvas.winfo_rooty()
        return ImageGrab.grab(
            (x, y, x + canvas.winfo_width(), y + canvas.winfo_height())
        )

    images = []

    def label(x, y, text, size, color="#183832"):
        # Some Linux Tk builds omit CJK glyphs even when Noto is installed.
        font_path = Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
        if not font_path.exists():
            canvas.create_text(
                x, y, text=text, font=("TkDefaultFont", size), fill=color
            )
            return
        font = ImageFont.truetype(str(font_path), size, index=2)
        layer = Image.new("RGBA", (int(font.getlength(text)) + 12, size * 2))
        ImageDraw.Draw(layer).text(
            (layer.width // 2, size), text, font=font, fill=color, anchor="mm"
        )
        images.append(ImageTk.PhotoImage(layer))
        canvas.create_image(x, y, image=images[-1])

    label(310, 52, f"待复核岗位 {len(tasks)} 个　·　生成本地清单", 22)
    x = rng.choice([18, 218, 418])
    target = canvas.create_rectangle(x, 110, x + 178, 178, fill="#18795d", outline="")
    label(x + 89, 144, "生成清单", 18, "white")
    completed = []

    def click(e):
        if target in canvas.find_overlapping(e.x, e.y, e.x, e.y):
            completed.extend(tasks)
            canvas.itemconfig(target, fill="#304453")
            label(310, 208, "复核清单已生成", 16)

    canvas.bind("<Button-1>", click)
    try:
        root.update()
        before = capture()
        px, py = locate(before)
        if not auto:
            from tkinter.messagebox import askokcancel

            if not askokcancel(
                "确认操作", f"单击教学窗口 ({px}, {py})，在 .runs 内生成一份新清单？"
            ):
                return
        now = capture()
        if before.tobytes() != now.tobytes() or before.size != now.size:
            raise ValueError("stale screen")
        cx = int(px * canvas.winfo_width() / now.width)
        cy = int(py * canvas.winfo_height() / now.height)
        if target not in canvas.find_overlapping(cx, cy, cx, cy):
            raise ValueError("wrong control")
        canvas.event_generate("<Button-1>", x=cx, y=cy)
        after = capture()
        if completed != tasks or after.tobytes() == before.tobytes():
            raise ValueError("not verified")
        from uuid import uuid4

        folder = Path(".runs") / ("desktop-" + uuid4().hex)
        folder.mkdir(parents=True)
        before.save(folder / "before.png")
        after.save(folder / "after.png")
        (folder / "review.json").write_text(json.dumps(completed), encoding="utf8")
        print(folder, len(completed))
    finally:
        root.destroy()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("report", type=Path)
    p.add_argument("--seed", type=int, default=3)
    args = p.parse_args()
    demo(args.report, seed=args.seed)
