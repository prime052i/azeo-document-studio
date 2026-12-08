"""Optional offline PDF approval signatures and explicit-anchor verification."""
from dataclasses import dataclass
from hashlib import sha256
from importlib.metadata import PackageNotFoundError, version
from io import BytesIO
import logging

from .native_pdf import inspect

MAX_CREDENTIAL = 2 * 1024 * 1024

# Validation failures can contain certificate subjects, URLs and document data.
# These libraries report failures to our caller through exceptions and statuses.
for _namespace in ("pyhanko", "pyhanko_certvalidator"):
    _logger = logging.getLogger(_namespace)
    _logger.addHandler(logging.NullHandler())
    _logger.propagate = False


def available() -> bool:
    try:
        return version("pyHanko") == "0.38.2"
    except PackageNotFoundError:
        return False


def sign_copy(pdf: bytes, identity: bytes, passphrase: str) -> bytes:
    if not available():
        raise ValueError("Install the optional signing adapter")
    from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter
    from pyhanko.pdf_utils.misc import PdfError
    from pyhanko.sign import signers
    from pyhanko.sign.general import SigningError

    source = inspect(pdf)
    if "/Perms" in source.root_object or "/AcroForm" in source.root_object:
        raise ValueError("Signing currently requires an unsigned PDF without existing form fields")
    if not 1 <= len(identity) <= MAX_CREDENTIAL or len(passphrase) > 256:
        raise ValueError("Signing identity or passphrase exceeds its limit")
    try:
        signer = signers.SimpleSigner.load_pkcs12_data(identity, [], passphrase.encode() or None)
    except (ValueError, AttributeError, TypeError) as exc:
        raise ValueError("Cannot open the selected PKCS#12 identity") from exc
    if signer.signing_cert.public_key.algorithm not in {"rsa", "ec"}:
        raise ValueError("Choose an RSA or EC signing identity")
    try:
        writer = IncrementalPdfFileWriter(BytesIO(pdf))
        metadata = signers.PdfSignatureMetadata(field_name="Approval", md_algorithm="sha256")
        result = signers.PdfSigner(metadata, signer=signer).sign_pdf(writer).getvalue()
    except (PdfError, SigningError, ValueError) as exc:
        raise ValueError("Cannot incrementally sign the selected PDF") from exc
    if len(result) > 52 * 1024 * 1024:
        raise ValueError("Signed copy exceeds its output budget")
    return result


@dataclass(frozen=True)
class SignatureReport:
    field: str
    fingerprint: str
    intact: bool
    signature_valid: bool
    coverage: str
    modification: str
    trust: str
    revocation: str


def _der(blob: bytes) -> bytes:
    from asn1crypto import pem

    if not 1 <= len(blob) <= MAX_CREDENTIAL:
        raise ValueError("Certificate or revocation list exceeds the validation budget")
    return pem.unarmor(blob)[2] if pem.detect(blob) else blob


def verify(pdf: bytes, anchor: bytes | None = None, crl: bytes | None = None) -> list[SignatureReport]:
    if not available():
        raise ValueError("Install the optional signing adapter")
    from asn1crypto import crl as asn_crl, x509
    from pyhanko.pdf_utils.misc import PdfError
    from pyhanko.pdf_utils.reader import PdfFileReader
    from pyhanko.sign import validation
    from pyhanko.sign.validation.errors import SignatureValidationError
    from pyhanko.sign.validation.settings import KeyUsageConstraints
    from pyhanko_certvalidator import ValidationContext

    inspect(pdf)
    try:
        roots = [x509.Certificate.load(_der(anchor), strict=True)] if anchor is not None else []
        lists = [asn_crl.CertificateList.load(_der(crl), strict=True)] if crl is not None else []
        signatures = PdfFileReader(BytesIO(pdf)).embedded_signatures
    except (PdfError, ValueError, KeyError, TypeError) as exc:
        raise ValueError("Cannot read the signature structure or supplied evidence") from exc
    if len(signatures) > 16:
        raise ValueError("Validation supports at most 16 signatures")

    reports = []
    usage = KeyUsageConstraints(key_usage={"digital_signature", "non_repudiation"}, match_all_key_usages=False)
    for signature in signatures:
        try:
            context = ValidationContext(trust_roots=roots, allow_fetching=False, crls=lists,
                                        revocation_mode="require" if lists else "soft-fail")
            status = validation.validate_pdf_signature(signature, signer_validation_context=context,
                                                       ts_validation_context=context, key_usage_settings=usage)
            revocation = "unknown"
            if status.revoked:
                revocation = "revoked"
            elif lists and status.trusted and status.validation_path is not None and len(status.validation_path) > 0:
                revocation = "verified from supplied list"
            reports.append(SignatureReport(
                field=str(signature.field_name),
                fingerprint=sha256(signature.signer_cert.dump()).hexdigest(),
                intact=status.intact,
                signature_valid=status.intact and status.valid,
                coverage=status.coverage.name if status.coverage is not None else "UNKNOWN",
                modification=status.modification_level.name if status.modification_level is not None else "UNKNOWN",
                trust="trusted" if status.trusted else "untrusted",
                revocation=revocation,
            ))
        except (PdfError, SignatureValidationError, ValueError, KeyError, TypeError) as exc:
            raise ValueError("Cannot validate this signature with the supplied evidence") from exc
    return reports
