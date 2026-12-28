"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";

export default function PeriodLedgerRedirect() {
  const router = useRouter();
  useEffect(() => {
    router.replace("/risk-assessment/universe?view=ledger");
  }, [router]);
  return null;
}
