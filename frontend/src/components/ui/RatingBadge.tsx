export function RatingBadge({ rating }: { rating: string }) {
  const val = rating.trim().toUpperCase();
  const styles =
    val === "H" || val === "EH" || val === "VH"
      ? "border-rose-200 bg-rose-50 text-rose-800"
      : val === "M"
      ? "border-amber-200 bg-amber-50 text-amber-800"
      : val === "L"
      ? "border-emerald-200 bg-emerald-50 text-emerald-800"
      : "border-slate-200 bg-slate-50 text-slate-700";

  return (
    <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 font-mono text-[10px] font-bold ${styles}`}>
      {val}
    </span>
  );
}
