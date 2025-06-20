import { createFileRoute } from "@tanstack/react-router";

export const Route = createFileRoute("/(authenticated)/workspace/$workName")({
  component: Page,
});

function Page() {
  const { workName } = Route.useParams();
  return <div className="p-2">Hello from {workName}!</div>;
}
