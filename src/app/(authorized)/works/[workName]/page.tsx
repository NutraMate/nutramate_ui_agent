export default async function Page({
  params,
}: { params: Promise<{ workName: string }> }) {
  const { workName } = await params;

  return <div>Work {workName}</div>;
}
