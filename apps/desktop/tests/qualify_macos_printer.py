"""Send a synthetic held job to the installed user's Azeo queue and reopen its delivery."""
from io import BytesIO
import os
from pathlib import Path
import subprocess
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
        result = subprocess.check_output(["/usr/bin/lp", "-h", "/private/var/run/cupsd", "-d", queue,
                                         "-t", token, str(source)], text=True)
        job = result.split()[3]
        # Only read the target for this submission. Get the UUID from the local scheduler.
        number = int(job.rsplit("-", 1)[1])
        attrs = Path(tmp) / "attributes.test"
        attrs.write_text("{\nOPERATION Get-Job-Attributes\nGROUP operation-attributes-tag\n"
                         "ATTR charset attributes-charset utf-8\nATTR language attributes-natural-language en\n"
                         f"ATTR uri job-uri ipp://localhost/jobs/{number}\n"
                         "ATTR keyword requested-attributes job-uuid\nSTATUS successful-ok\n}\n")
        report = subprocess.check_output(["/usr/bin/ipptool", "-tv", f"ipp://localhost/printers/{queue}", str(attrs)], text=True)
        uuid = next(line.split("urn:uuid:")[1].strip() for line in report.splitlines() if "job-uuid (uri)" in line)
        target = inbox / f"Print-{uuid}-01.pdf"
        for _ in range(90):
            if target.exists() and job not in subprocess.check_output(["/usr/bin/lpstat", "-o", queue], text=True):
                break
            time.sleep(1)
        else:
            raise RuntimeError(f"Job {job} did not complete delivery")
        assert target.read_bytes() == source.read_bytes()
        reader = PdfReader(target)
        assert [p.extract_text().strip() for p in reader.pages] == [token, "Second qualification page"]
        assert target.stat().st_mode & 0o077 == 0
        target.unlink()  # Only the generated, byte-verified qualification fixture.
        print("Delivered two pages byte-for-byte, reopened both, and drained the submitted job.")


if __name__ == "__main__":
    main()
