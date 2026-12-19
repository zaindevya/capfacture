import { JobClient } from "@/components/job/job-client";

interface JobPageProps {
  params: Promise<{ id: string }>;
}

export default async function JobPage({ params }: JobPageProps) {
  const { id } = await params;
  return <JobClient jobId={id} />;
}
