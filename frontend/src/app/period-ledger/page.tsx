import { redirect } from "next/navigation";

export default function PeriodLedgerRedirectPage() {
  redirect("/audit-plan?view=ledger");
}
