import Modal from "./Modal";

export default function ConfirmationDialog({ open, title, message, confirmLabel = "Confirm", tone = "primary", onConfirm, onClose, busy = false }) {
  return (
    <Modal open={open} title={title} onClose={onClose}>
      <p className="mb-6 text-lg">{message}</p>
      <div className="flex flex-wrap gap-3">
        <button className={`btn ${tone === "danger" ? "btn-danger" : "btn-primary"}`} onClick={onConfirm} disabled={busy}>
          {busy ? "Working…" : confirmLabel}
        </button>
        <button className="btn btn-ghost" onClick={onClose}>Cancel</button>
      </div>
    </Modal>
  );
}
