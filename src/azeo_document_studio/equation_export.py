"""Source crop, LaTeX and Office Math projections of the same native formula."""
from collections.abc import Callable
from hashlib import sha256
from io import BytesIO, StringIO
from math import ceil, floor

from PIL import Image

from .document_model import NativePage
from .equations import Equation

MAX_EQUATIONS = 256
MAX_CROP_PIXELS = 48_000_000


def crop_rect(page: NativePage, equation: Equation, image: Image.Image) -> tuple[int, int, int, int]:
    x0,y0,x1,y1 = equation.bounds
    sx, sy = image.width/page.geometry.width, image.height/page.geometry.height
    return max(0,floor(x0*sx)), max(0,floor(y0*sy)), min(image.width,ceil(x1*sx)), min(image.height,ceil(y1*sy))


class EquationGallery:
    def __init__(self) -> None:
        self.pages: list[dict] = []
        self.content = StringIO()
        self.pixels = self.regions = 0

    def add(self, page: NativePage, image: Image.Image, page_path: str, write: Callable[[str,bytes],None]) -> None:
        regions = []
        warnings = list(page.equation_warnings)
        for index, eq in enumerate(page.equations,1):
            rect = crop_rect(page,eq,image)
            area = (rect[2]-rect[0])*(rect[3]-rect[1])
            name = f"p{page.number}-eq{index}"
            if area <= 0 or self.pixels+area > MAX_CROP_PIXELS or self.regions >= MAX_EQUATIONS:
                warnings.append("Formula crop budget reached. Review remaining regions in the source page.")
                break
            self.pixels += area
            self.regions += 1
            with image.crop(rect) as crop, BytesIO() as stream:
                crop.save(stream, format="PNG")
                payload = stream.getvalue()
            path = f"assets/equations/{name}.png"
            write(path,payload)
            if not self.content.tell():
                self.content.write("# Equations\n")
            self.content.write(f"\n## Page {page.number}, equation {index}\n\n![Source equation]({path})\n\n")
            latex = eq.latex()
            span = None
            if latex:
                self.content.write("$$\n")
                start = self.content.tell()
                self.content.write(latex)
                span = [start,self.content.tell()]
                self.content.write("\n$$\n\n")
            self.content.write(eq.review+"\n")
            regions.append({"id":name,"bounds":eq.bounds,"pixel_rect":rect,"path":path,
                            "sha256":sha256(payload).hexdigest(),"latex":latex,"markdown_range":span,
                            "review":eq.review,"caption_line_id":eq.caption})
        self.pages.append({"page":page.number,"page_image":page_path,"regions":regions,"warnings":warnings})
