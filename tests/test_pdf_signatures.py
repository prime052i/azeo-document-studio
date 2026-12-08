from io import BytesIO

import pytest
from pypdf import PdfReader

from azeo_document_studio.pdf_signatures import available,sign_copy,verify
from signature_samples import signature_material
from privacy_samples import privacy_sample

pytestmark=pytest.mark.skipif(not available(),reason="optional local signature adapter")


@pytest.fixture(scope="module")
def signed():
    identity,root,good,bad=signature_material()
    source=privacy_sample()
    return source, sign_copy(source,identity,"fixture-password"),root,good,bad,identity


def test_signature_integrity_and_local_trust(signed):
    source,pdf,root,good,bad,identity=signed
    assert pdf.startswith(source) and len(PdfReader(BytesIO(pdf)).pages)==2
    assert verify(source)==[]
    [unknown]=verify(pdf)
    assert unknown.signature_valid and unknown.intact and unknown.trust=="untrusted"
    [trusted]=verify(pdf,root)
    assert trusted.trust=="trusted" and trusted.coverage=="ENTIRE_FILE" and trusted.revocation=="unknown"
    [checked]=verify(pdf,root,good)
    assert checked.trust=="trusted" and checked.revocation=="verified from supplied list"
    [revoked]=verify(pdf,root,bad)
    assert revoked.trust=="untrusted" and revoked.revocation=="revoked"


def test_signed_edit_wrong_identity_and_tamper(signed):
    source,pdf,root,_,_,identity=signed
    altered=pdf.replace(b"PUBLIC HEADER",b"ALTERD HEADER",1)
    [report]=verify(altered,root)
    assert not report.intact and not report.signature_valid
    with pytest.raises(ValueError):
        sign_copy(pdf,identity,"fixture-password")
    with pytest.raises(ValueError,match="PKCS"):
        sign_copy(source,identity,"wrong")

def test_local_api_and_independent_cms_verification(signed,tmp_path):
    import base64
    import shutil
    import subprocess
    from asn1crypto import cms
    from cryptography import x509
    from cryptography.hazmat.primitives.serialization import Encoding
    from fastapi.testclient import TestClient
    from azeo_document_studio.app import app,TOKEN
    source,pdf,root,_,_,identity=signed
    client=TestClient(app)
    hdr={"X-Azeo-Token":TOKEN}
    ids=[]
    try:
        key=client.post("/api/documents",headers=hdr,files={"file":("input.pdf",source)}).json()["id"];ids.append(key)
        route=f"/api/documents/{key}/signed-copy"
        assert client.post(route,json={}).status_code==403
        response=client.post(route,headers=hdr,json={"identity":base64.b64encode(identity).decode(),"passphrase":"fixture-password"})
        assert response.status_code==200 and response.content.startswith(source)
        key=client.post("/api/documents",headers=hdr,files={"file":("signed.pdf",response.content)}).json()["id"];ids.append(key)
        report=client.post(f"/api/documents/{key}/verify-signatures",headers=hdr,json={"root":base64.b64encode(root).decode()}).json()
        assert report[0]["trust"]=="trusted"
    finally:
        for key in ids:client.delete(f"/api/documents/{key}",headers=hdr)
    exe=shutil.which("openssl")
    if not exe:pytest.skip("Independent OpenSSL executable unavailable")
    record=PdfReader(BytesIO(pdf)).get_fields()["Approval"]["/V"]
    a,b,c,d=map(int,record["/ByteRange"])
    (tmp_path/"content").write_bytes(pdf[a:a+b]+pdf[c:c+d])
    (tmp_path/"signature").write_bytes(cms.ContentInfo.load(bytes(record["/Contents"])).dump())
    (tmp_path/"ca.pem").write_bytes(x509.load_der_x509_certificate(root).public_bytes(Encoding.PEM))
    subprocess.run([exe,"cms","-verify","-binary","-inform","DER","-in","signature","-content","content",
                    "-CAfile","ca.pem","-purpose","any","-out","checked"],cwd=tmp_path,check=True,capture_output=True)
    assert (tmp_path/"checked").read_bytes()==(tmp_path/"content").read_bytes()


def test_later_incremental_revision(signed):
    from pyhanko.pdf_utils.generic import NameObject, TextStringObject
    from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter

    _, pdf, root, *_ = signed
    revision = IncrementalPdfFileWriter(BytesIO(pdf))
    revision.root[NameObject("/Lang")] = TextStringObject("en")
    revision.update_root()
    updated = BytesIO()
    revision.write(updated)
    [report] = verify(updated.getvalue(), root)
    assert report.intact and report.signature_valid
    assert report.coverage == "ENTIRE_REVISION" and report.modification != "NONE"
