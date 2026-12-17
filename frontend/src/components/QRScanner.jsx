import { useEffect, useRef, useState } from "react";

export default function QRScanner({ onDetect, hint }) {
  const [cameraError, setCameraError] = useState("");
  const [manual, setManual] = useState("");
  const [manualError, setManualError] = useState("");
  const detectRef = useRef(onDetect);
  detectRef.current = onDetect;

  useEffect(() => {
    let scanner;
    let stopped = false;
    async function start() {
      try {
        const { Html5Qrcode } = await import("html5-qrcode");
        scanner = new Html5Qrcode("qr-reader");
        await scanner.start(
          { facingMode: "environment" },
          { fps: 8, qrbox: { width: 220, height: 220 } },
          (text) => {
            if (stopped) return;
            stopped = true;
            scanner.stop().catch(() => {});
            detectRef.current(text);
          },
          () => {},
        );
      } catch {
        if (!stopped) setCameraError("Camera access was blocked or no camera is available. Enter the checkpoint code instead.");
      }
    }
    start();
    return () => {
      stopped = true;
      if (!scanner) return;
      try {
        const result = scanner.stop();
        if (result && typeof result.catch === "function") result.catch(() => {});
      } catch {
        try { scanner.clear(); } catch { /* The camera library throws if the scanner never started. */ }
      }
    };
  }, []);

  const submitManual = (event) => {
    event.preventDefault();
    if (manual.trim().length < 3) {
      setManualError("Enter the checkpoint code from the sign.");
      return;
    }
    setManualError("");
    onDetect(manual.trim());
  };

  return (
    <div className="space-y-4">
      <div id="qr-reader" className="overflow-hidden rounded-3xl bg-navy" />
      {cameraError && <p role="alert" className="rounded-2xl bg-amber-50 p-3 text-amber-950">{cameraError}</p>}
      <form onSubmit={submitManual} className="space-y-3">
        <label className="block font-semibold text-navy" htmlFor="checkpoint-code">Checkpoint code</label>
        <input id="checkpoint-code" className={`field ${manualError ? "field-error" : ""}`} value={manual} onChange={(event) => setManual(event.target.value)} aria-invalid={Boolean(manualError)} aria-describedby={manualError ? "checkpoint-error" : undefined} placeholder="For example, HOSP-REG" />
        {manualError && <p id="checkpoint-error" role="alert" className="font-semibold text-rose-800">{manualError}</p>}
        <button className="btn btn-primary" type="submit">Check this code</button>
      </form>
      {hint && (
        <details className="rounded-2xl bg-lavender p-4 text-lavender-ink">
          <summary className="cursor-pointer font-semibold">Sample code for this stop</summary>
          <p className="mt-2">Demonstration aid: <span className="font-semibold">{hint}</span>. A deployed building would print this on the checkpoint sign. Scanning does not prove GPS location.</p>
        </details>
      )}
    </div>
  );
}
