import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Connexion Espace Cabinet",
};

export default function ConnexionLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return children;
}
