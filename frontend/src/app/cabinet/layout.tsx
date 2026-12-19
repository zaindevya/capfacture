import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Espace Cabinet",
};

export default function CabinetLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return children;
}
