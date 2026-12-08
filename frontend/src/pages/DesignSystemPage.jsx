import { Eye, Heart, Sparkles, TrendingUp, Users } from "lucide-react";
import { useState } from "react";
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import {
  AssistantMascot,
  AuthShowcaseIllustration,
  HeroCreatorIllustration,
} from "../components/illustrations/CreatorIllustrations";
import {
  Badge,
  Button,
  Card,
  ChartCard,
  ConfidenceBadge,
  DemoBadge,
  EmptyState,
  ErrorState,
  IconTile,
  Input,
  LoadingSkeleton,
  Modal,
  PermissionExpiredBanner,
  ProgressRing,
  QuotaBanner,
  Select,
  StatCard,
  Tabs,
  Toast,
  Toggle,
  UnavailableMetricNotice,
} from "../components/ui";

const SAMPLE_SERIES = [
  { date: "Week 1", views: 1800 },
  { date: "Week 2", views: 2450 },
  { date: "Week 3", views: 2120 },
  { date: "Week 4", views: 3420 },
];

export default function DesignSystemPage() {
  const [toggleOn, setToggleOn] = useState(true);
  const [tabVal, setTabVal] = useState("overview");
  const [modalOpen, setModalOpen] = useState(false);
  const [toastMsg, setToastMsg] = useState("Saved settings preview toast.");

  return (
    <div className="bg-lavender-canvas min-h-screen px-4 py-10 text-ink">
      <div className="mx-auto max-w-content space-y-8">
        <header className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <Badge tone="primary">Design System Showcase</Badge>
            <h1 className="mt-2 font-heading text-3xl font-extrabold text-ink">
              CreatorLens AI Component Library
            </h1>
            <p className="text-sm text-ink-2">
              Design tokens, UI primitives, data display, honesty states, and custom illustrations.
            </p>
          </div>
          <Button onClick={() => setModalOpen(true)}>Open Preview Modal</Button>
        </header>

        <Toast message={toastMsg} onDismiss={() => setToastMsg("")} />

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <StatCard
            label="Total Views"
            value="12.5K"
            deltaPct={12}
            subtext="vs prior 28d"
            icon={Eye}
            tone="danger"
            definition="Total video views across your synced window."
          />
          <StatCard
            label="Likes"
            value="892"
            deltaPct={8}
            subtext="observed change"
            icon={Heart}
            tone="accent"
          />
          <StatCard
            label="Followers"
            value="+620"
            deltaPct={15}
            subtext="channel growth"
            icon={Users}
            tone="primary"
          />
          <StatCard
            label="Engagement"
            value="6.2%"
            deltaPct={-3}
            subtext="likes + comments / views"
            icon={TrendingUp}
            tone="success"
          />
        </div>

        <div className="grid gap-6 lg:grid-cols-2">
          <Card title="Buttons, Badges & Icon Tiles" subtitle="Primary, outline, ghost, and danger variants">
            <div className="flex flex-wrap items-center gap-3">
              <Button>Primary CTA</Button>
              <Button variant="outline">Outline</Button>
              <Button variant="ghost">Ghost</Button>
              <Button variant="danger">Danger</Button>
            </div>
            <div className="mt-5 flex flex-wrap items-center gap-2">
              <DemoBadge />
              <ConfidenceBadge level="high" />
              <ConfidenceBadge level="medium" />
              <ConfidenceBadge level="low" />
              <Badge tone="success">Completed</Badge>
              <Badge tone="warning">Coming soon</Badge>
            </div>
            <div className="mt-5 flex items-center gap-3">
              <IconTile icon={Sparkles} tone="primary" />
              <IconTile icon={Eye} tone="danger" />
              <IconTile icon={Heart} tone="accent" />
              <IconTile icon={TrendingUp} tone="success" />
            </div>
          </Card>

          <Card title="Forms, Toggles & Tabs" subtitle="Consistent 4px-grid form controls">
            <div className="space-y-4">
              <Tabs
                value={tabVal}
                onChange={setTabVal}
                items={[
                  { value: "overview", label: "Overview" },
                  { value: "youtube", label: "YouTube" },
                  { value: "instagram", label: "Instagram" },
                ]}
              />
              <div className="grid gap-3 sm:grid-cols-2">
                <Input id="ds-email" label="Creator Email" placeholder="you@example.com" helper="Official OAuth only." />
                <Select id="ds-lang" label="Language">
                  <option value="en">English</option>
                  <option value="hi">Hindi</option>
                </Select>
              </div>
              <Toggle
                checked={toggleOn}
                onChange={setToggleOn}
                label="Two-Factor Authentication"
                description="Protects account & OAuth credentials"
              />
            </div>
          </Card>
        </div>

        <div className="grid gap-6 lg:grid-cols-3">
          <Card title="Progress Ring" subtitle="Transparent health score component">
            <div className="flex flex-col items-center py-2">
              <ProgressRing score={72} max={100} label="Health" />
              <p className="mt-3 text-sm font-semibold text-ink">Good Performance</p>
            </div>
          </Card>

          <ChartCard
            className="lg:col-span-2"
            title="Smooth Area Trajectory"
            subtitle="Dashed faint gridlines and violet area gradient fill"
            summary="Sample weekly progression showing smooth spline interpolation."
          >
            <div className="h-52 w-full">
              <ResponsiveContainer width="100%" height={200} minWidth={200}>
                <AreaChart data={SAMPLE_SERIES}>
                  <defs>
                    <linearGradient id="dsGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#6D4AFF" stopOpacity={0.28} />
                      <stop offset="95%" stopColor="#6D4AFF" stopOpacity={0.02} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="4 4" stroke="#E6E1F5" vertical={false} />
                  <XAxis dataKey="date" tick={{ fontSize: 11, fill: "#5B5775" }} axisLine={false} tickLine={false} />
                  <YAxis tick={{ fontSize: 11, fill: "#5B5775" }} axisLine={false} tickLine={false} />
                  <Tooltip />
                  <Area type="monotone" dataKey="views" stroke="#6D4AFF" strokeWidth={2.5} fill="url(#dsGrad)" dot={{ r: 4, fill: "#6D4AFF" }} />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </ChartCard>
        </div>

        <Card title="Required UI States" subtitle="Loading, empty, error, expired permission, quota, and unavailable metric">
          <div className="grid gap-4 md:grid-cols-2">
            <LoadingSkeleton rows={2} />
            <EmptyState
              title="No experiments recorded yet"
              description="Create your first experiment to compare treated uploads against prior baseline controls."
              actionLabel="Start Experiment"
              onAction={() => {}}
            />
            <ErrorState message="Could not reach the analytics server." onRetry={() => {}} />
            <div className="space-y-3">
              <PermissionExpiredBanner platform="YouTube" onReconnect={() => {}} />
              <QuotaBanner detail="Resets on the 1st of next month." />
              <UnavailableMetricNotice reason="Instagram does not expose retention curves via Graph API." />
            </div>
          </div>
        </Card>

        <Card title="Custom SVG Illustrations" subtitle="Purpose-built compositions for Landing, Auth, and Assistant">
          <div className="grid gap-6 md:grid-cols-3 items-center">
            <div className="rounded-card bg-auth-panel p-4">
              <AuthShowcaseIllustration />
            </div>
            <HeroCreatorIllustration />
            <AssistantMascot />
          </div>
        </Card>

        <Modal open={modalOpen} onClose={() => setModalOpen(false)} title="Preview Modal">
          <p className="text-sm text-ink-2">This modal uses the shared popover shadow and keyboard focus styling.</p>
          <div className="mt-4 flex justify-end gap-2">
            <Button variant="outline" size="sm" onClick={() => setModalOpen(false)}>Close</Button>
          </div>
        </Modal>
      </div>
    </div>
  );
}
