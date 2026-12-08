"""Render MathML from exported LaTeX and Word OMML and compare their structure."""
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

from lxml import etree
from playwright.sync_api import sync_playwright

from azeo_document_studio.core import convert
from equation_samples import equation_pages

ROOT = Path(__file__).resolve().parents[1]


def check(stylesheet: Path) -> None:
    source = equation_pages()
    with ZipFile(BytesIO(convert(source,"md")[0])) as archive:
        data = json.loads(archive.read("equations.json"))
        candidates = [r["latex"] for p in data["pages"] for r in p["regions"] if r["latex"]]
    script = """
        const katex = require('katex');
        const values = JSON.parse(require('fs').readFileSync(0,'utf8'));
        process.stdout.write(JSON.stringify(values.map(s => katex.renderToString(s, {output:'mathml',trust:false}))));
    """
    rendered = subprocess.run(["node","-e",script],cwd=ROOT/"apps/desktop",input=json.dumps(candidates),
                              text=True,capture_output=True,check=True)
    katex = json.loads(rendered.stdout)
    transform = etree.XSLT(etree.parse(str(stylesheet)),access_control=etree.XSLTAccessControl.DENY_ALL)
    with ZipFile(BytesIO(convert(source,"docx","equations")[0])) as archive:
        xml = etree.fromstring(archive.read("word/document.xml"))
        word = [etree.tostring(transform(eq),encoding="unicode") for eq in xml.xpath('//*[local-name()="oMath"]')]
    assert len(katex)==len(word)==4
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome",headless=True)
        page = browser.new_page()
        for representations in (katex,word):
            page.set_content("<style>math{font-size:36px}</style>"+"".join("<div>"+s+"</div>" for s in representations))
            assert page.locator("math").count()==4
            assert page.locator("msup").count()==page.locator("msubsup").count()==page.locator("mfrac").count()==1
            for selector,texts,above,below in (("msup",["c","2"],1,0),("msubsup",["v","0","12"],2,1),
                                               ("mfrac",["7","9"],0,1)):
                children = page.locator(selector).locator(":scope > *")
                assert children.all_text_contents()==texts
                a,b = children.nth(above).bounding_box(),children.nth(below).bounding_box()
                assert a["y"]+a["height"]/2 < b["y"]+b["height"]/2
            visible = page.locator("math").evaluate_all("""nodes=>nodes.map(n=>[...n.querySelectorAll('mi,mo,mn')].map(t=>t.textContent).join(''))""")
            assert visible==["E=mc2","v012=4","y=79","π=2"]
        print(f"Chrome {browser.version}: four candidate symbol sequences, script and fraction positions matched in both projections")
        browser.close()


if __name__=="__main__":
    check(Path(sys.argv[1]))
