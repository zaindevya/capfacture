import { JobClient } from "@/components/job/job-client";

interface JobPageProps {
  params: Promise<{ id: string }>;
  searchParams: Promise<{ payment?: string }>;
}

export default async function JobPage({ params, searchParams }: JobPageProps) {
  const { id } = await params;
  const { payment } = await searchParams;
  return <JobClient jobId={id} paymentStatus={payment} />;
}
