from datetime import datetime, timedelta, timezone

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import pkcs12
from cryptography.x509.oid import NameOID


def signature_material() -> tuple[bytes,bytes,bytes,bytes]:
    now=datetime.now(timezone.utc)
    ca_key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    def name(label):
        return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,label)])
    def cert(subject,public,serial,ca):
        return (x509.CertificateBuilder().subject_name(name(subject)).issuer_name(name("Fixture root"))
            .public_key(public).serial_number(serial).not_valid_before(now-timedelta(days=1)).not_valid_after(now+timedelta(days=1))
            .add_extension(x509.BasicConstraints(ca=ca,path_length=None),critical=True)
            .add_extension(x509.KeyUsage(not ca,not ca,False,False,False,ca,ca,None,None),critical=True)
            .add_extension(x509.SubjectKeyIdentifier.from_public_key(public),critical=False)
            .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()),critical=False)
            .sign(ca_key,hashes.SHA256()))
    root=cert("Fixture root",ca_key.public_key(),101,True)
    leaf=cert("Fixture signer",key.public_key(),102,False)
    identity=pkcs12.serialize_key_and_certificates(b"test",key,leaf,[root],serialization.BestAvailableEncryption(b"fixture-password"))
    base=(x509.CertificateRevocationListBuilder().issuer_name(root.subject).last_update(now-timedelta(hours=1)).next_update(now+timedelta(hours=6))
          .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()),False))
    revoked=x509.RevokedCertificateBuilder().serial_number(102).revocation_date(now-timedelta(minutes=5)).build()
    enc=serialization.Encoding.DER
    return identity,root.public_bytes(enc),base.sign(ca_key,hashes.SHA256()).public_bytes(enc),base.add_revoked_certificate(revoked).sign(ca_key,hashes.SHA256()).public_bytes(enc)
