"""File formats advertised to the shell must have a usable, type-specific icon."""
import json
from pathlib import Path
import plistlib

from PIL import Image


DESKTOP = Path(__file__).resolve().parents[1] / "apps" / "desktop" / "src-tauri"
FORMATS = {"pdf", "md", "markdown", "docx", "xlsx", "pptx"}


def test_document_icons_match_desktop_inputs() -> None:
    plist = plistlib.loads((DESKTOP / "Info.plist").read_bytes())
    types = plist["CFBundleDocumentTypes"]
    assert {ext for item in types for ext in item["CFBundleTypeExtensions"]} == FORMATS
    assert len({item["CFBundleTypeIconFile"] for item in types}) == 5
    icons = DESKTOP / "icons" / "documents"
    mac = json.loads((DESKTOP / "tauri.macos.conf.json").read_text())["bundle"]["resources"]
    win = json.loads((DESKTOP / "tauri.windows.conf.json").read_text())["bundle"]["resources"]
    hooks = (DESKTOP.parent / "windows" / "document-associations.nsh").read_text()
    for item in types:
        ext = item["CFBundleTypeExtensions"][0]
        assert item["LSItemContentTypes"]
        assert mac[f"icons/documents/{ext}.icns"] == item["CFBundleTypeIconFile"]
        assert win[f"icons/documents/{ext}.ico"] == f"document-icons/{ext}.ico"
        for alias in item["CFBundleTypeExtensions"]:
            assert f'!insertmacro AzeoOfferExtension "{alias}" "{ext}"' in hooks
        with Image.open(icons / (ext + ".icns")) as icon:
            assert (512, 512, 2) in icon.info["sizes"]
            # iconutil stores 16px 1x in ic04, which Pillow omits from its size list.
            assert {b"ic04", b"ic11", b"ic10"} <= icon.icns.dct.keys()
        with Image.open(icons / (ext + ".ico")) as icon:
            assert {(16, 16), (32, 32), (48, 48), (256, 256)} <= icon.ico.sizes()
            tiny = icon.ico.getimage((16, 16)).convert("RGBA")
            assert tiny.getchannel("A").getextrema() == (0, 255) and tiny.getpixel((8, 8))[3] == 255
