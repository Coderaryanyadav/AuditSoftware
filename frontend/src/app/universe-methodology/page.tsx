"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";

export default function UniverseMethodologyRedirect() {
  const router = useRouter();
  useEffect(() => {
    router.replace("/risk-assessment/universe?view=rules");
  }, [router]);
  return null;
}
