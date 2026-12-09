"""Rebuild the document ICNS and ICO artwork on macOS using the project venv."""
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFilter, ImageFont
import reportlab

DEST = Path(__file__).resolve().parent / "documents"
FONT = Path(reportlab.__file__).parent / "fonts" / "VeraBd.ttf"
COLORS = {"pdf": "#A4322F", "md": "#57458E", "docx": "#235C98",
          "xlsx": "#176A50", "pptx": "#AA4928"}


def document_icon(ext: str, size: int) -> Image.Image:
    """Draw in a 256-unit grid, with simplified artwork for small shell icons."""
    grid = max(256, size)
    factor = grid / 256
    def points(values):
        return [round(v * factor) for v in values]

    color = COLORS[ext]
    mask = Image.new("L", (grid, grid))
    body = ImageDraw.Draw(mask)
    body.rounded_rectangle(points((37, 13, 217, 241)), radius=round(13*factor), fill=255)
    body.polygon(points((156, 9, 220, 9, 220, 73)), fill=0)
    shadow = Image.new("RGBA", mask.size, (20, 32, 50))
    shadow.putalpha(mask.filter(ImageFilter.GaussianBlur(3*factor)).point(lambda a: a//3))
    sheet = Image.new("RGBA", mask.size, "#FAFBFD")
    d = ImageDraw.Draw(sheet)
    d.rounded_rectangle(points((37, 13, 217, 241)), radius=round(13*factor),
                        outline="#9DA9B6", width=max(1, round(2*factor)))
    d.polygon(points((156, 9, 156, 73, 220, 73)), fill="#D0D9E2")
    compact = size <= 24
    band = 177 if compact else 160
    d.rectangle(points((34, band, 220, 246)), fill=color)
    def line(coords, width=8):
        d.line(points(coords), fill=color, width=round(width*factor), joint="curve")

    if ext == "pdf":
        # Stacked sheets represent the fixed pages of a PDF.
        line((85, 81, 85, 137, 146, 137))
        d.rounded_rectangle(points((101, 68, 165, 121)), radius=round(3*factor),
                            outline=color, width=round(8*factor))
    elif ext == "md":
        line((77, 127, 77, 83, 96, 105, 115, 83, 115, 127), 9)
        line((153, 81, 153, 122), 9)
        line((135, 109, 153, 128, 171, 109), 9)
    elif ext == "docx":
        for y, end in [(86, 163), (106, 163), (126, 134)]:
            line((83, y, end, y))
    elif ext == "xlsx":
        d.rectangle(points((84, 78, 165, 132)), outline=color, width=round(7*factor))
        line((85, 96, 164, 96), 7)
        line((116, 96, 116, 130), 7)
    elif ext == "pptx":
        d.rectangle(points((82, 78, 167, 121)), outline=color, width=round(7*factor))
        line((125, 121, 125, 137), 7)
        line((106, 137, 144, 137), 7)
    if not compact:
        font = ImageFont.truetype(str(FONT), round(43*factor))
        d.text(points((127, 200)), ext.upper(), font=font, fill="white", anchor="mm")
    shadow.paste(sheet, (0, 0), mask)
    return shadow.resize((size, size), Image.Resampling.LANCZOS)


def main() -> None:
    DEST.mkdir(exist_ok=True)
    for ext in COLORS:
        with TemporaryDirectory() as folder:
            iconset = Path(folder) / (ext + ".iconset")
            iconset.mkdir()
            images = {n: document_icon(ext, n) for n in (16, 24, 32, 48, 64, 128, 256, 512, 1024)}
            for n in (16, 32, 128, 256, 512):
                images[n].save(iconset / f"icon_{n}x{n}.png")
                images[n*2].save(iconset / f"icon_{n}x{n}@2x.png")
            run(["iconutil", "-c", "icns", str(iconset), "-o", str(DEST / (ext + ".icns"))], check=True)
            frames = [images[n] for n in (16, 24, 32, 48, 64, 128, 256)]
            frames[-1].save(DEST / (ext + ".ico"), sizes=[im.size for im in frames], append_images=frames[:-1])


if __name__ == "__main__":
    main()
