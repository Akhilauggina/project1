export default function SampleBanner({ text }) {
  return (
    <p className="rounded-2xl bg-lavender px-4 py-3 text-lavender-ink">
      {text || "Sample data. These institutions are fictional. Accessibility details describe the sample records, not a real building. Unknown status is not accessible."}
    </p>
  );
}
