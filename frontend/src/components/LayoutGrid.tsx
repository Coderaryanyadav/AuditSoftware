"use client";

import { useEffect, useState, type ReactNode } from "react";

export interface LayoutGridItem {
  id: string;
  title: string;
  span?: "full" | "half";
  content: ReactNode;
}

interface LayoutGridProps {
  storageKey: string;
  items: LayoutGridItem[];
  readOnly?: boolean;
  className?: string;
}

/**
 * Reusable drag-and-drop customizable grid persisted per screen in localStorage.
 * Supports HTML5 drag-and-drop AND keyboard/trackpad ← / → reordering.
 */
export function LayoutGrid({
  storageKey,
  items,
  readOnly = false,
  className = "grid grid-cols-1 gap-4 xl:grid-cols-2",
}: LayoutGridProps) {
  const defaultOrder = items.map((i) => i.id);
  const [order, setOrder] = useState<string[]>(defaultOrder);
  const [editing, setEditing] = useState(false);
  const [dragIdx, setDragIdx] = useState<number | null>(null);

  useEffect(() => {
    if (typeof window === "undefined") return;
    try {
      const saved = window.localStorage.getItem(storageKey);
      if (!saved) return;
      const parsed = JSON.parse(saved) as string[];
      if (Array.isArray(parsed)) {
        const valid = parsed.filter((id) => defaultOrder.includes(id));
        const missing = defaultOrder.filter((id) => !valid.includes(id));
        setOrder([...valid, ...missing]);
      }
    } catch {
      setOrder(defaultOrder);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [storageKey]);

  function persist(next: string[]) {
    setOrder(next);
    if (typeof window !== "undefined") {
      window.localStorage.setItem(storageKey, JSON.stringify(next));
    }
  }

  function move(fromIdx: number, toIdx: number) {
    if (fromIdx === toIdx || toIdx < 0 || toIdx >= order.length) return;
    const next = [...order];
    const [moved] = next.splice(fromIdx, 1);
    next.splice(toIdx, 0, moved);
    persist(next);
  }

  const orderedItems = order
    .map((id) => items.find((i) => i.id === id))
    .filter((i): i is LayoutGridItem => Boolean(i));

  return (
    <div className="space-y-2.5">
      {!readOnly && (
        <div className="flex items-center justify-end gap-2">
          {editing && (
            <button
              type="button"
              onClick={() => persist(defaultOrder)}
              className="h-7 rounded-lg border border-slate-200 bg-white px-2.5 text-[11px] font-semibold text-slate-600 hover:bg-slate-50"
            >
              Reset Layout
            </button>
          )}
          <button
            type="button"
            onClick={() => setEditing((v) => !v)}
            className={`h-7 rounded-lg px-3 text-[11px] font-semibold ${
              editing
                ? "bg-amber-600 text-white hover:bg-amber-700"
                : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
            }`}
          >
            {editing ? "Done Customizing" : "Customize Layout"}
          </button>
        </div>
      )}

      <div className={className}>
        {orderedItems.map((item, idx) => (
          <div
            key={item.id}
            draggable={editing}
            onDragStart={(e) => {
              if (!editing) return;
              setDragIdx(idx);
              e.dataTransfer.effectAllowed = "move";
              e.dataTransfer.setData("text/plain", String(idx));
            }}
            onDragOver={(e) => {
              if (!editing) return;
              e.preventDefault();
              e.dataTransfer.dropEffect = "move";
            }}
            onDrop={(e) => {
              if (!editing) return;
              e.preventDefault();
              if (dragIdx !== null) move(dragIdx, idx);
              setDragIdx(null);
            }}
            onDragEnd={() => setDragIdx(null)}
            className={`${item.span === "full" ? "xl:col-span-2" : ""} ${
              editing
                ? `relative cursor-grab rounded-xl ring-2 ring-dashed p-0.5 active:cursor-grabbing ${
                    dragIdx === idx ? "ring-sky-500 opacity-75" : "ring-slate-300"
                  }`
                : ""
            }`}
          >
            {editing && (
              <div className="mb-1 flex items-center justify-between rounded-t-lg bg-slate-100 px-3 py-1 text-[11px] font-semibold text-slate-700">
                <span>⋮⋮ {item.title}</span>
                <span className="flex items-center gap-1">
                  <button
                    type="button"
                    disabled={idx === 0}
                    onClick={() => move(idx, idx - 1)}
                    className="rounded border border-slate-300 bg-white px-1.5 text-[11px] hover:bg-slate-50 disabled:opacity-30"
                  >
                    ←
                  </button>
                  <button
                    type="button"
                    disabled={idx === orderedItems.length - 1}
                    onClick={() => move(idx, idx + 1)}
                    className="rounded border border-slate-300 bg-white px-1.5 text-[11px] hover:bg-slate-50 disabled:opacity-30"
                  >
                    →
                  </button>
                </span>
              </div>
            )}
            {item.content}
          </div>
        ))}
      </div>
    </div>
  );
}
