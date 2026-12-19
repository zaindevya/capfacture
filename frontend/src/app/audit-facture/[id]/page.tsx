import { AuditClient } from "@/components/audit/audit-client";

export default async function AuditResultPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  return <AuditClient jobId={id} />;
}
