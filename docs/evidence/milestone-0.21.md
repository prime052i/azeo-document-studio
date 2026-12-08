# 0.21 Certificate signatures and offline verification

## Scope and acceptance

The current editor protects signed input from page edits. Add an optional local signing and verification adapter for PDF approval signatures. Sign a separate copy using an explicitly chosen PKCS#12 identity. Report cryptographic integrity, signed revision coverage, certificate trust and revocation evidence separately. Keep root selection explicit and remote fetching disabled. Never log or retain passphrases or signing identities. Preserve original bytes in incremental output.

Exercise a generated local test identity and trust root, modified bytes, wrong password, untrusted signer, missing revocation evidence and preexisting signatures. Evaluate the adapter and transitive licenses before packaging. Use local synthetic credentials only for qualification. Rollback removes the optional profile.

## Supported profile

Signing appends one SHA-256 approval signature using an RSA or EC key. The reader accepts up to sixteen embedded signatures. For each one, it reports the signer certificate fingerprint, byte integrity, cryptographic validity, change classification, coverage, explicit-anchor trust and offline revocation result. Missing revocation evidence produces an unknown result. A later incremental revision can preserve a valid signature on an earlier revision. Signed documents remain protected from ordinary page edits.

The native host restricts the worker to the selected input files and a separate temporary output. It sends the passphrase over standard input, then atomically saves the copy to the chosen destination. The browser uses an authenticated loopback JSON POST and keeps the PKCS#12 material in memory. Each evidence file is limited to 2 MiB. The dependency loggers do not forward certificate subjects or exception details to the application log.

## Dependency review

The optional adapter pins pyHanko 0.38.2 on Python 3.11 or later. The inspected wheel SHA-256 was `041051105ddf3ace6571605ddccae0f3e444a6e99f0bd54ec88281684282ad41`. The installation report identified MIT licensing for pyHanko, pyhanko-certvalidator, asn1crypto, oscrypto, tzlocal and uritools. aiohttp, multidict, yarl, aiosignal, frozenlist and propcache include permissive Apache or MIT terms. aiohappyeyeballs carries PSF terms. Release qualification still requires a complete archive-specific SBOM, notices and security review. [Upstream distribution](https://pypi.org/project/pyHanko/0.38.2/) [Validation documentation](https://pyhanko.readthedocs.io/)

## Verification on Apple Silicon

- `python -m pytest -q tests/test_pdf_signatures.py` passed four tests with the signing extra. OpenSSL CMS verification reconstructed the signed bytes using the PDF ByteRange and verified them against the generated root. Other checks covered a wrong password, modified bytes, an incremental change after signing, missing trust, missing revocation data and a revoked certificate.
- `.venv/bin/python -m pytest -q` passed 128 with 14 optional skips. The layout, OCR and signing environment passed all 142 with `AZEO_OCR_MODELS=/tmp/azeo-ocr-10-models python -m pytest -q`. The warnings concerned the existing Starlette client and a deprecated DSA import in pyHanko.
- Chrome 158.0.8127.108 completed `python tests/browser_markdown_smoke.py <port> --signatures`, downloaded a signed copy, reopened it and checked both trusted and revoked results. The TypeScript production build, six Node tests, eleven Rust tests and all-target/all-feature Clippy passed.
- The macOS test shell completed both `run_native.py <smoke-binary> --signatures` and `--verify-signatures`. It used generated picker selections, passed the passphrase through the private worker channel, saved a separate copy, and verified trusted status against local evidence. The harness reopened the output and checked the preserved source.
- The ad-hoc sealed Apple Silicon development archive passed deep strict code-sign verification and `check_packaged_worker.py <worker> --signatures --privacy` after extraction. The packaged worker signed a separate PDF and identified the revoked fixture. Archive SHA-256 is `d3acfd6d778da9061102f0303630c03a4f0c82f3fdd64a7436a96c1fe8086308`.

Native Windows remains pending. This profile does not cover system keychains, hardware tokens, certification permissions, trusted timestamps, long-term validation or independent interoperability certification.
