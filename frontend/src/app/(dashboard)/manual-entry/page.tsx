"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { toast } from "sonner";
import { candidatesApi } from "@/services/api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Select } from "@/components/ui/select";

const manualSchema = z.object({
  full_name: z.string().min(2, "Full name is required"),
  email: z.string().email("Valid email is required"),
  phone: z.string().min(8, "Phone number is required"),
  location: z.string().min(2, "Location is required"),
  preferred_role: z.string().optional(),
  total_experience: z.string().optional(),
  current_company: z.string().optional(),
  skills: z.string().optional(),
  tools: z.string().optional(),
  work_mode: z.string().optional(),
  notes: z.string().optional(),
  expected_ctc: z.string().optional(),
  notice_period: z.string().optional(),
});

type ManualForm = z.infer<typeof manualSchema>;

export default function ManualEntryPage() {
  const router = useRouter();
  const [loading, setLoading] = useState(false);
  const { register, handleSubmit, formState: { errors } } = useForm<ManualForm>({
    resolver: zodResolver(manualSchema),
  });

  const onSubmit = async (data: ManualForm) => {
    setLoading(true);
    try {
      const payload = {
        full_name: data.full_name,
        email: data.email,
        phone: data.phone,
        location: data.location,
        preferred_role: data.preferred_role || undefined,
        total_experience: data.total_experience ? parseFloat(data.total_experience) : undefined,
        current_company: data.current_company || undefined,
        skills: data.skills ? data.skills.split(",").map((s) => s.trim()).filter(Boolean) : [],
        tools: data.tools ? data.tools.split(",").map((s) => s.trim()).filter(Boolean) : [],
        work_mode: data.work_mode || undefined,
        notes: data.notes || undefined,
        expected_ctc: data.expected_ctc ? parseFloat(data.expected_ctc) : undefined,
        notice_period: data.notice_period || undefined,
      };
      const res = await candidatesApi.createManual(payload);
      if (res.data.is_duplicate) {
        toast.warning("Duplicate detected — profile saved with duplicate flag");
      } else {
        toast.success("Candidate created");
      }
      router.push(`/candidates/${res.data.id}`);
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      toast.error(typeof msg === "string" ? msg : "Failed to create candidate");
    } finally {
      setLoading(false);
    }
  };

  const req = (name: keyof ManualForm) =>
    errors[name] ? <p className="text-xs text-red-500 mt-1">{errors[name]?.message}</p> : null;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Manual Entry</h1>
        <p className="text-muted-foreground">Personal information fields marked * are required</p>
      </div>

      <form onSubmit={handleSubmit(onSubmit)}>
        <div className="grid gap-6 lg:grid-cols-2">
          <Card>
            <CardHeader><CardTitle>Personal Information *</CardTitle></CardHeader>
            <CardContent className="space-y-4">
              <div>
                <label className="text-sm font-medium">Full Name *</label>
                <Input {...register("full_name")} className="mt-1" />
                {req("full_name")}
              </div>
              <div>
                <label className="text-sm font-medium">Email *</label>
                <Input type="email" {...register("email")} className="mt-1" />
                {req("email")}
              </div>
              <div>
                <label className="text-sm font-medium">Phone *</label>
                <Input {...register("phone")} className="mt-1" />
                {req("phone")}
              </div>
              <div>
                <label className="text-sm font-medium">Location *</label>
                <Input {...register("location")} className="mt-1" />
                {req("location")}
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader><CardTitle>Professional Information</CardTitle></CardHeader>
            <CardContent className="space-y-4">
              <div>
                <label className="text-sm font-medium">Preferred Role</label>
                <Input {...register("preferred_role")} className="mt-1" />
              </div>
              <div>
                <label className="text-sm font-medium">Experience (years)</label>
                <Input type="number" step="0.5" {...register("total_experience")} className="mt-1" />
              </div>
              <div>
                <label className="text-sm font-medium">Current Company</label>
                <Input {...register("current_company")} className="mt-1" />
              </div>
              <div>
                <label className="text-sm font-medium">Skills (comma-separated)</label>
                <Input {...register("skills")} placeholder="Python, React" className="mt-1" />
              </div>
              <div>
                <label className="text-sm font-medium">Tools (comma-separated)</label>
                <Input {...register("tools")} placeholder="Jira, Docker, AWS" className="mt-1" />
              </div>
              <div>
                <label className="text-sm font-medium">Work Mode</label>
                <Select {...register("work_mode")} className="mt-1">
                  <option value="">Select...</option>
                  <option value="online">Online</option>
                  <option value="hybrid">Hybrid</option>
                  <option value="offline">Offline</option>
                </Select>
              </div>
              <div>
                <label className="text-sm font-medium">Notes</label>
                <Textarea {...register("notes")} className="mt-1" />
              </div>
            </CardContent>
          </Card>
        </div>
        <div className="mt-6 flex justify-end gap-3">
          <Button type="button" variant="outline" onClick={() => router.back()}>Cancel</Button>
          <Button type="submit" disabled={loading}>{loading ? "Saving..." : "Create Candidate"}</Button>
        </div>
      </form>
    </div>
  );
}
