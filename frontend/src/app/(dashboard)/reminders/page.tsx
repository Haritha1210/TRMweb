"use client";

import { useEffect, useState, useCallback } from "react";
import Link from "next/link";
import { Bell, Check, Trash2, Calendar, Clock } from "lucide-react";
import { toast } from "sonner";
import { operationsApi } from "@/services/api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { formatDate } from "@/lib/utils";

interface FollowUp {
  id: number;
  candidate_id: number;
  follow_up_date: string;
  follow_up_time?: string;
  reminder_note?: string;
  is_completed: boolean;
  candidate_name?: string;
}

export default function RemindersPage() {
  const [reminders, setReminders] = useState<FollowUp[]>([]);
  const [filter, setFilter] = useState<"pending" | "all">("pending");
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await operationsApi.listFollowups(filter === "pending");
      setReminders(res.data);
    } catch {
      toast.error("Failed to load reminders");
    } finally {
      setLoading(false);
    }
  }, [filter]);

  useEffect(() => { load(); }, [load]);

  const complete = useCallback(async (id: number) => {
    setReminders((prev) => prev.map((r) => r.id === id ? { ...r, is_completed: true } : r));
    try {
      await operationsApi.completeFollowup(id);
      toast.success("Reminder completed");
    } catch {
      toast.error("Failed to update reminder");
      load();
    }
  }, [load]);

  const remove = useCallback(async (id: number) => {
    setReminders((prev) => prev.filter((r) => r.id !== id));
    try {
      await operationsApi.deleteFollowup(id);
      toast.success("Reminder deleted");
    } catch {
      toast.error("Failed to delete reminder");
      load();
    }
  }, [load]);

  const pending = reminders.filter((r) => !r.is_completed);
  const overdue = pending.filter((r) => new Date(r.follow_up_date) < new Date(new Date().toDateString()));

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
            <Bell className="h-7 w-7 text-primary" />
            Reminders
          </h1>
          <p className="text-muted-foreground">
            {pending.length} pending · {overdue.length} overdue
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant={filter === "pending" ? "default" : "outline"} size="sm" onClick={() => setFilter("pending")}>
            Pending
          </Button>
          <Button variant={filter === "all" ? "default" : "outline"} size="sm" onClick={() => setFilter("all")}>
            All
          </Button>
        </div>
      </div>

      {loading ? (
        <div className="flex h-40 items-center justify-center">
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent" />
        </div>
      ) : reminders.length === 0 ? (
        <Card>
          <CardContent className="py-12 text-center text-muted-foreground">
            No reminders yet. Schedule follow-ups from a candidate profile.
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-4">
          {reminders.map((r) => (
            <Card key={r.id} className={r.is_completed ? "opacity-60" : ""}>
              <CardHeader className="pb-2">
                <div className="flex items-start justify-between">
                  <div>
                    <CardTitle className="text-base">
                      <Link href={`/candidates/${r.candidate_id}`} className="text-primary hover:underline">
                        {r.candidate_name || `Candidate #${r.candidate_id}`}
                      </Link>
                    </CardTitle>
                    <div className="mt-1 flex items-center gap-3 text-sm text-muted-foreground">
                      <span className="flex items-center gap-1">
                        <Calendar className="h-3.5 w-3.5" />
                        {formatDate(r.follow_up_date)}
                      </span>
                      {r.follow_up_time && (
                        <span className="flex items-center gap-1">
                          <Clock className="h-3.5 w-3.5" />
                          {r.follow_up_time}
                        </span>
                      )}
                    </div>
                  </div>
                  {!r.is_completed && (
                    <div className="flex gap-2">
                      <Button size="sm" variant="outline" onClick={() => complete(r.id)}>
                        <Check className="h-4 w-4" />
                      </Button>
                      <Button size="sm" variant="ghost" onClick={() => remove(r.id)}>
                        <Trash2 className="h-4 w-4 text-red-500" />
                      </Button>
                    </div>
                  )}
                </div>
              </CardHeader>
              {r.reminder_note && (
                <CardContent className="pt-0">
                  <p className="text-sm bg-amber-50 border border-amber-100 rounded-lg p-3">{r.reminder_note}</p>
                </CardContent>
              )}
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}