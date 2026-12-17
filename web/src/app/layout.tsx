import type { Metadata } from "next";
import type { ReactNode } from "react";
import { Theme } from "@astryxdesign/core/theme";
import { SmoothScrollProvider } from "@/components/SmoothScrollProvider";
import { themes, defaultThemeSlug } from "../astryx-themes";
import "./globals.css";

export const metadata: Metadata = {
  title: "Sikka Wealth — Personalized Portfolios, Built Around You",
  description:
    "Invitation-only early access to Sikka Wealth. Three disciplined portfolios personalized around your goals—held directly in your own account with zero commissions.",
  icons: {
    icon: "/favicon.svg",
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: ReactNode;
}>) {
  return (
    <html lang="en">
      <head>
        <link
          rel="stylesheet"
          href="https://api.fontshare.com/v2/css?f[]=switzer@400,500,600,700&display=swap"
        />
      </head>
      <body className="font-sans antialiased overflow-x-clip bg-[#FFFFFF] text-[#182418] tabular-nums">
        <Theme theme={themes[defaultThemeSlug]}>
          <SmoothScrollProvider>{children}</SmoothScrollProvider>
        </Theme>
      </body>
    </html>
  );
}
