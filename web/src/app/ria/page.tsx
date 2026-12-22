import type { Metadata } from "next";
import { InvitationPortal } from "@/components/InvitationPortal";

export const metadata: Metadata = {
  title: "Sikka Wealth — Fee-Only Advisory (Early Access)",
  description:
    "Early access portal for Sikka Wealth's future SEBI RIA advisory offering.",
  robots: {
    index: false,
    follow: false,
  },
};

export default function RiaPage() {
  return <InvitationPortal />;
}
