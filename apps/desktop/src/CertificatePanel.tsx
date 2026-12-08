import { useEffect, useRef, useState } from "react";

export type SignatureReport = {
  field: string; fingerprint: string; intact: boolean; signature_valid: boolean;
  coverage: string; modification: string; trust: string; revocation: string;
};
type Props = {
  initialMode: "sign" | "verify";
  close: () => void;
  busy: boolean;
  sign: (passphrase: string) => void;
  verify: (root: boolean, crl: boolean) => Promise<SignatureReport[] | null>;
};

export function CertificatePanel({ close, busy, sign, verify, initialMode }: Props) {
  const dialog = useRef<HTMLDialogElement>(null);
  const password = useRef<HTMLInputElement>(null);
  const [mode, setMode] = useState<string>(initialMode);
  const [root, setRoot] = useState(false), [crl, setCrl] = useState(false);
  const [reports, setReports] = useState<SignatureReport[] | null>(null);
  const [message, setMessage] = useState("");
  useEffect(() => { dialog.current?.showModal(); }, []);

  async function check() {
    setMessage(""); setReports(null);
    try {
      const result = await verify(root, crl);
      setReports(result);
      if (result === null) setMessage("Verification cancelled");
      else if (result.length === 0) setMessage("No PDF signatures");
    } catch (error) { setMessage(String(error)); }
  }

  return <dialog ref={dialog} aria-labelledby="certificate-heading"
    onCancel={e => { e.preventDefault(); if (!busy) close(); }}>
    <h2 id="certificate-heading">Document certificates</h2>
    <fieldset disabled={busy}>
      <label>Operation <select value={mode} onChange={e => {
        setMode(e.target.value); setReports(null); setMessage("");
      }}><option value="verify">Verify signatures</option><option value="sign">Sign a separate copy</option></select></label>
      {mode === "sign" ? <form onSubmit={e => { e.preventDefault(); sign(password.current!.value); }}>
        <label>Identity passphrase <input type="password" ref={password} maxLength={256} autoComplete="off"/></label>
        <button>Choose identity and save…</button>
      </form> : <>
        <label><input type="checkbox" checked={root} onChange={e => setRoot(e.target.checked)}/>Choose a local trust root</label>
        <label><input type="checkbox" checked={crl} onChange={e => setCrl(e.target.checked)}/>Choose a local revocation list</label>
        <button onClick={check}>Verify signatures</button>
      </>}
    </fieldset>
    <div aria-live="polite">{message}{reports?.map((r, index) =>
      <section key={index}><h3>{r.field}</h3><dl>
        {[["Bytes intact", String(r.intact)], ["Signature valid", String(r.signature_valid)], ["Coverage", r.coverage],
          ["Changes", r.modification], ["Trust", r.trust], ["Revocation", r.revocation], ["SHA-256", r.fingerprint]]
          .map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}
      </dl></section>)}</div>
    <button disabled={busy} onClick={close}>Close</button>
  </dialog>;
}
