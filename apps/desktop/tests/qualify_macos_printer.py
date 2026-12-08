"""Send a synthetic held job to the installed user's Azeo queue and reopen its delivery."""
from io import BytesIO
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from uuid import uuid4

from pypdf import PdfReader
from reportlab.pdfgen.canvas import Canvas


def main() -> None:
    queue = f"Azeo_Studio_PDF_{os.getuid()}"
    inbox = Path.home() / "Library/Application Support/Azeo Document Studio/Print Inbox"
    token = "Azeo-qualification-" + uuid4().hex
    content = BytesIO()
    doc = Canvas(content, pagesize=(300, 400), invariant=True)
    for label in (token, "Second qualification page"):
        doc.drawString(20, 350, label)
        doc.showPage()
    doc.save()
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "Qualification.pdf"
        source.write_bytes(content.getvalue())
        appkit = "--appkit" in sys.argv
        if appkit:
            executable = Path(tmp) / "appkit-print"
            subprocess.run(["xcrun", "clang", "-fobjc-arc", "-framework", "AppKit",
                            str(Path(__file__).with_suffix(".m")), "-o", str(executable)], check=True)
            subprocess.run([str(executable), "Azeo Studio PDF", token], check=True, timeout=45)
        else:
            subprocess.run(["/usr/bin/lp", "-h", "/private/var/run/cupsd", "-d", queue,
                            "-t", token, str(source)], check=True, capture_output=True)

        # AppKit returns before its new job is necessarily visible to Get-Jobs.
        attrs = Path(tmp) / "attributes.test"
        attrs.write_text("{\nOPERATION Get-Jobs\nGROUP operation-attributes-tag\n"
                         "ATTR charset attributes-charset utf-8\nATTR language attributes-natural-language en\n"
                         "ATTR uri printer-uri $uri\nATTR name requesting-user-name $user\n"
                         "ATTR boolean my-jobs true\nATTR keyword which-jobs all\n"
                         "ATTR keyword requested-attributes job-id,job-name,job-uuid\nSTATUS successful-ok\n}\n")
        import re
        for _ in range(20):
            report = subprocess.check_output(["/usr/bin/ipptool", "-tv", f"ipp://localhost/printers/{queue}", str(attrs)], text=True)
            # Each job forms its own attribute group; ordering among attributes is arbitrary.
            groups = re.split(r"(?:\n\s*-- separator --)", report)
            hit = next((g for g in groups if re.search(r"job-name \([^)]*\) = "+re.escape(token)+r"\s*(?:\n|$)", g)), None)
            if hit:
                number = int(re.search(r"job-id \(integer\) = (\d+)",hit).group(1))
                uuid = re.search(r"job-uuid \(uri\) = urn:uuid:([a-f0-9-]+)",hit).group(1)
                break
            time.sleep(.5)
        else:
            raise RuntimeError("The scheduler did not report the qualification job")
        job = f"{queue}-{number}"
        target = inbox / f"Print-{uuid}-01.pdf"
        for _ in range(90):
            if target.exists() and job not in subprocess.check_output(["/usr/bin/lpstat", "-o", queue], text=True):
                break
            time.sleep(1)
        else:
            raise RuntimeError(f"Job {job} did not complete delivery")
        reader = PdfReader(target)
        if appkit:
            assert len(reader.pages) == 1 and "Azeo AppKit print qualification" in reader.pages[0].extract_text()
        else:
            assert target.read_bytes() == source.read_bytes()
            assert [p.extract_text().strip() for p in reader.pages] == [token, "Second qualification page"]
        assert target.stat().st_mode & 0o077 == 0
        target.unlink()  # Only the generated, byte-verified qualification fixture.
        helper = Path("/Applications/Azeo Document Studio.app/Contents/MacOS/azeo-print-capture")
        subprocess.run([str(helper), queue, str(inbox)], check=True)
        assert not target.exists(), "An acknowledged print job was delivered twice"
        print("Delivered and reopened native AppKit drawing" if appkit else "Delivered two CLI pages byte-for-byte")
        print("The submitted job drained and a capture retry created no duplicate")


if __name__ == "__main__":
    main()
