export function KpiSkeletonGrid({ count = 4 }: { count?: number }) {
  return (
    <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2 lg:grid-cols-4">
      {Array.from({ length: count }).map((_, i) => (
        <div key={i} className="animate-pulse rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm">
          <div className="h-3 w-28 rounded bg-slate-200" />
          <div className="mt-3 h-7 w-16 rounded bg-slate-200" />
          <div className="mt-2 h-2.5 w-32 rounded bg-slate-100" />
        </div>
      ))}
    </div>
  );
}

export function PanelSkeleton({ heightClass = "h-56" }: { heightClass?: string }) {
  return (
    <div className={`animate-pulse rounded-xl border border-[#E5E9F0] bg-white p-5 shadow-sm ${heightClass}`}>
      <div className="h-4 w-48 rounded bg-slate-200" />
      <div className="mt-4 space-y-3">
        <div className="h-3 w-full rounded bg-slate-100" />
        <div className="h-3 w-5/6 rounded bg-slate-100" />
        <div className="h-3 w-4/6 rounded bg-slate-100" />
        <div className="h-3 w-3/6 rounded bg-slate-100" />
      </div>
    </div>
  );
}
