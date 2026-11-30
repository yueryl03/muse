"use client";

import {
  Bar,
  BarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

export function UsageChart({
  data,
}: {
  data: { model: string; jobs: number }[];
}) {
  return (
    <div className="h-48 w-full min-w-0">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} barSize={28}>
          <XAxis
            dataKey="model"
            axisLine={false}
            tickLine={false}
            tick={{ fill: "var(--ink-muted)", fontSize: 12 }}
          />
          <YAxis hide />
          <Tooltip
            cursor={{ fill: "var(--bronze-soft)" }}
            contentStyle={{
              background: "var(--bg-elevated)",
              border: "1px solid var(--line)",
              borderRadius: 2,
              color: "var(--ink)",
              fontSize: 12,
            }}
          />
          <Bar dataKey="jobs" fill="var(--bronze)" radius={2} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
