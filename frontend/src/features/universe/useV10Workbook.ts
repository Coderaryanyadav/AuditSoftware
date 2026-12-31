"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { apiFetch } from "@/lib/api";
import type { V10Workbook } from "@/lib/v10";

const _cache = new Map<string, { data: V10Workbook; fetchedAt: number }>();
const _listeners = new Set<(fy: string, data: V10Workbook) => void>();
// Serve instant cached data for 15s across screen switches; any save updates cache immediately
const STALE_MS = 15_000;

export function setCachedV10Workbook(data: V10Workbook): void {
  const key = data.active_fy;
  _cache.set(key, { data, fetchedAt: Date.now() });
  _listeners.forEach((fn) => fn(key, data));
}

export function invalidateV10Cache(fy?: string): void {
  if (fy) {
    _cache.delete(fy);
  } else {
    _cache.clear();
  }
}

/**
 * Shared client-side query cache for the 4-tab Audit Universe module.
 * Zero external dependencies — air-gapped safe and keeps all tabs synchronized immediately.
 */
export function useV10Workbook(requestedFy: string) {
  const [wb, setWb] = useState<V10Workbook | null>(() => _cache.get(requestedFy)?.data ?? null);
  const [loading, setLoading] = useState<boolean>(() => !_cache.has(requestedFy));
  const [error, setError] = useState<string | null>(null);
  const reqSeqRef = useRef(0);

  const load = useCallback(async (fy: string, force = false): Promise<V10Workbook | null> => {
    const cached = _cache.get(fy);
    if (!force && cached && Date.now() - cached.fetchedAt < STALE_MS) {
      setWb(cached.data);
      setLoading(false);
      return cached.data;
    }
    const seq = ++reqSeqRef.current;
    if (cached) {
      setWb(cached.data);
      setLoading(false);
    } else {
      setLoading(true);
    }
    setError(null);
    try {
      const qs = fy ? `?active_fy=${encodeURIComponent(fy)}` : "";
      const data = await apiFetch<V10Workbook>(`/api/v1/v10/workbook${qs}`);
      if (seq !== reqSeqRef.current) return null;
      setCachedV10Workbook(data);
      setWb(data);
      return data;
    } catch (err) {
      if (seq !== reqSeqRef.current) return null;
      setError(err instanceof Error ? err.message : "Failed to load Audit Universe.");
      return null;
    } finally {
      if (seq === reqSeqRef.current) setLoading(false);
    }
  }, []);

  useEffect(() => {
    const onUpdate = (fy: string, data: V10Workbook) => {
      if (fy === requestedFy) setWb(data);
    };
    _listeners.add(onUpdate);
    return () => {
      _listeners.delete(onUpdate);
    };
  }, [requestedFy]);

  return {
    wb,
    setWb: setCachedV10Workbook,
    loading,
    error,
    setError,
    load,
    invalidate: invalidateV10Cache,
  };
}
