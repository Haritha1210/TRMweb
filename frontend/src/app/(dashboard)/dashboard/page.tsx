"use client";

import { useEffect, useState } from "react";
import {
  Users, Star, Clock, CheckCircle, XCircle, FileText, Bell, Copy,
} from "lucide-react";
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, Legend,
} from "recharts";
import { dashboardApi } from "@/services/api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { formatDate } from "@/lib/utils";

const COLORS = ["#3b82f6", "#10b981", "#f59e0b", "#8b5cf6", "#ef4444", "#6b7280"];

interface Metrics {
  total_resumes: number;
  interested: number;
  in_progress: number;
  completed: number;
  rejected: number;
  duplicates_removed: number;
  followups_pending: number;
}

const metricCards = [
  { key: "total_resumes", label: "Total Resumes", icon: FileText, color: "text-blue-600 bg-blue-50" },
  { key: "interested", label: "Interested", icon: Star, color: "text-emerald-600 bg-emerald-50" },
  { key: "in_progress", label: "In Progress", icon: Clock, color: "text-amber-600 bg-amber-50" },
  { key: "completed", label: "Completed", icon: CheckCircle, color: "text-green-600 bg-green-50" },
  { key: "rejected", label: "Rejected", icon: XCircle, color: "text-red-600 bg-red-50" },
  { key: "duplicates_removed", label: "Duplicates Removed", icon: Copy, color: "text-purple-600 bg-purple-50" },
  { key: "followups_pending", label: "Follow-ups Pending", icon: Bell, color: "text-orange-600 bg-orange-50" },
];

export default function DashboardPage() {
  const [data, setData] = useState<{
    metrics: Metrics;
    charts: {
      funnel: { label: string; value: number }[];
      role_distribution: { label: string; value: number }[];
      experience_distribution: { label: string; value: number }[];
      location_distribution: { label: string; value: number }[];
    };
    recent_activity: { id: number; type: string; title: string; description: string; timestamp: string }[];
    upcoming_followups: { id: number; follow_up_date: string; reminder_note?: string; candidate_name?: string }[];
  } | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const cached = typeof window !== "undefined" ? sessionStorage.getItem("trms_dashboard") : null;
    if (cached) {
      try { setData(JSON.parse(cached)); setLoading(false); } catch {}
    }
    dashboardApi.get()
      .then((res) => {
        setData(res.data);
        try { sessionStorage.setItem("trms_dashboard", JSON.stringify(res.data)); } catch {}
      })
      .catch(() => { if (!cached) setLoading(false); })
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="flex h-64 items-center justify-center">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent" />
      </div>
    );
  }

  const metrics = data?.metrics || {} as Metrics;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">WiseRecruitment Dashboard</h1>
        <p className="text-muted-foreground">Recruitment overview and analytics</p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4 xl:grid-cols-7">
        {metricCards.map(({ key, label, icon: Icon, color }) => (
          <Card key={key}>
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className={`rounded-lg p-2 ${color}`}>
                  <Icon className="h-4 w-4" />
                </div>
                <div>
                  <p className="text-2xl font-bold">{metrics[key as keyof Metrics] ?? 0}</p>
                  <p className="text-xs text-muted-foreground">{label}</p>
                </div>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Recruitment Funnel</CardTitle>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={280}>
              <BarChart data={data?.charts?.funnel || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                <XAxis dataKey="label" tick={{ fontSize: 11 }} />
                <YAxis />
                <Tooltip />
                <Bar dataKey="value" fill="#3b82f6" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Role Distribution</CardTitle>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={280}>
              <PieChart>
                <Pie
                  data={data?.charts?.role_distribution || []}
                  dataKey="value"
                  nameKey="label"
                  cx="50%"
                  cy="50%"
                  outerRadius={90}
                  label
                >
                  {(data?.charts?.role_distribution || []).map((_, i) => (
                    <Cell key={i} fill={COLORS[i % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Experience Distribution</CardTitle>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={250}>
              <BarChart data={data?.charts?.experience_distribution || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                <XAxis dataKey="label" />
                <YAxis />
                <Tooltip />
                <Bar dataKey="value" fill="#10b981" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Location Distribution</CardTitle>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={250}>
              <BarChart data={data?.charts?.location_distribution || []} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                <XAxis type="number" />
                <YAxis dataKey="label" type="category" width={80} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="value" fill="#8b5cf6" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Recent Activity</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {(data?.recent_activity || []).length === 0 ? (
                <p className="text-sm text-muted-foreground">No recent activity</p>
              ) : (
                data?.recent_activity.map((item) => (
                  <div key={`${item.type}-${item.id}`} className="flex items-start gap-3 border-b pb-3 last:border-0">
                    <div className="mt-1 h-2 w-2 rounded-full bg-primary" />
                    <div className="flex-1">
                      <p className="text-sm font-medium">{item.title}</p>
                      <p className="text-xs text-muted-foreground">{item.description}</p>
                      <p className="text-xs text-muted-foreground mt-1">{formatDate(item.timestamp)}</p>
                    </div>
                  </div>
                ))
              )}
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Upcoming Follow-ups</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {(data?.upcoming_followups || []).length === 0 ? (
                <p className="text-sm text-muted-foreground">No upcoming follow-ups</p>
              ) : (
                data?.upcoming_followups.map((f) => (
                  <div key={f.id} className="rounded-lg border p-3">
                    <p className="text-sm font-medium">{f.candidate_name}</p>
                    <p className="text-xs text-muted-foreground">{formatDate(f.follow_up_date)}</p>
                    {f.reminder_note && <p className="text-xs mt-1">{f.reminder_note}</p>}
                  </div>
                ))
              )}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
