import AppShell from "../components/AppShell";
import { EmptyState } from "../components/ui/StateViews";

export default function ModuleRouteView({ title, subtitle }) {
  return (
    <AppShell title={title} subtitle={subtitle}>
      <EmptyState
        title={`${title} is ready for data`}
        description="Connect a channel in Connections (or explore Demo mode) to populate this view in upcoming milestones."
      />
    </AppShell>
  );
}
