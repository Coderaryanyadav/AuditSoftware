"use client";

import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { EmptyState } from "@/components/ui/EmptyState";
import { PageHeader } from "@/components/ui/PageHeader";
import { apiFetch } from "@/lib/api";

interface CustomFieldRow {
  id: number;
  target_module: string;
  field_key: string;
  label: string;
  field_type: string;
  is_required: boolean;
}

export default function CustomFieldsPage() {
  const [rows, setRows] = useState<CustomFieldRow[]>([]);
  const [targetModule, setTargetModule] = useState("OBS");
  const [fieldKey, setFieldKey] = useState("");
  const [label, setLabel] = useState("");
  const [fieldType, setFieldType] = useState("TEXT");
  const [isRequired, setIsRequired] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function load() {
    apiFetch<CustomFieldRow[]>("/api/v1/admin/custom-fields")
      .then(setRows)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load custom fields."));
  }

  useEffect(() => { load(); }, []);

  async function addField(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await apiFetch("/api/v1/admin/custom-fields", {
        method: "POST",
        body: JSON.stringify({
          target_module: targetModule,
          field_key: fieldKey.trim().toLowerCase().replace(/\s+/g, "_"),
          label: label.trim(),
          field_type: fieldType,
          is_required: isRequired,
        }),
      });
      setFieldKey(""); setLabel(""); setIsRequired(false);
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to add custom field.");
    }
  }

  return (
    <AppShell>
      <PageHeader
        title="Extensible Custom-Fields Schema Builder"
        code="ENT / AUD / OBS"
        subtitle="Add text, dropdown, number, date, or file fields to ENT, AUD, and OBS with zero code changes (stored in JSONB)."
      />
      {error && <div className="mb-3 rounded-lg border border-red-200 bg-red-50 px-4 py-2 text-xs text-red-800">{error}</div>}

      <form onSubmit={addField} className="mb-4 grid gap-2.5 rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm sm:grid-cols-6">
        <select value={targetModule} onChange={(e) => setTargetModule(e.target.value)} className="h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-xs">
          <option value="ENT">ENT — Entity</option>
          <option value="AUD">AUD — Audit</option>
          <option value="OBS">OBS — Observation</option>
        </select>
        <input required value={fieldKey} onChange={(e) => setFieldKey(e.target.value)} placeholder="field_key" className="h-9 rounded-lg border border-slate-300 px-3 font-mono text-xs" />
        <input required value={label} onChange={(e) => setLabel(e.target.value)} placeholder="Display Label" className="h-9 rounded-lg border border-slate-300 px-3 text-xs" />
        <select value={fieldType} onChange={(e) => setFieldType(e.target.value)} className="h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-xs">
          {["TEXT", "NUMBER", "DROPDOWN", "DATE", "FILE"].map((t) => <option key={t} value={t}>{t}</option>)}
        </select>
        <label className="inline-flex items-center gap-1.5 text-xs text-slate-700">
          <input type="checkbox" checked={isRequired} onChange={(e) => setIsRequired(e.target.checked)} /> Required
        </label>
        <button type="submit" className="h-9 rounded-lg bg-[#0F2540] px-3 text-xs font-semibold text-white hover:bg-[#1E324B]">+ Deploy Field</button>
      </form>

      {rows.length === 0 ? (
        <EmptyState title="No custom fields defined yet" description="Use the form above (HIA_CAE only) to extend ENT, AUD, or OBS schemas." />
      ) : (
        <div className="overflow-x-auto rounded-xl border border-[#E5E9F0] bg-white shadow-sm">
          <table className="min-w-full divide-y divide-slate-100 text-xs">
            <thead className="bg-slate-50/70 text-left text-[11px] font-bold uppercase tracking-wider text-slate-500">
              <tr>
                <th className="px-5 py-2.5">Module</th>
                <th className="px-5 py-2.5">Key</th>
                <th className="px-5 py-2.5">Label</th>
                <th className="px-5 py-2.5">Type</th>
                <th className="px-5 py-2.5">Required</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {rows.map((f) => (
                <tr key={f.id} className="hover:bg-slate-50/60">
                  <td className="px-5 py-2.5 font-mono text-[11px] font-semibold">{f.target_module}</td>
                  <td className="px-5 py-2.5 font-mono text-[11px] text-slate-600">{f.field_key}</td>
                  <td className="px-5 py-2.5 font-medium text-[#0F172A]">{f.label}</td>
                  <td className="px-5 py-2.5"><span className="rounded border border-indigo-200 bg-indigo-50 px-2 py-0.5 font-mono text-[11px] font-semibold text-indigo-800">{f.field_type}</span></td>
                  <td className="px-5 py-2.5 font-mono text-[11px]">{f.is_required ? "YES" : "NO"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </AppShell>
  );
}
