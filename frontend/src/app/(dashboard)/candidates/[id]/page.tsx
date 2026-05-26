"use client";

import { useEffect, useState, useCallback } from "react";
import Link from "next/link";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import {
  Mail, Phone, MapPin, Star, CheckCircle, XCircle, Clock,
  MessageSquare, Calendar, Save, Sparkles, Plus, X, Send,
} from "lucide-react";
import { toast } from "sonner";
import { candidatesApi, operationsApi } from "@/services/api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Textarea } from "@/components/ui/textarea";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { formatDate, formatDateTime } from "@/lib/utils";

interface Candidate {
  id: number;
  full_name: string;
  email?: string;
  phone?: string;
  location?: string;
  preferred_role?: string;
  total_experience?: number;
  relevant_experience?: number;
  current_company?: string;
  linkedin_url?: string;
  github_url?: string;
  portfolio_url?: string;
  status: string;
  skills: { id: number; name: string }[];
  tools?: string[];
  notes?: string;
  expected_ctc?: number;
  current_ctc?: number;
  work_mode?: string;
  notice_period?: string;
  availability?: string;
  resume_id?: number;
  created_at: string;
}

interface Interaction {
  id: number;
  interaction_type: string;
  comments: string;
  interaction_date: string;
  recruiter_name?: string;
}

const profileFields: [keyof Candidate, string][] = [
  ["full_name", "Full Name"],
  ["email", "Email"],
  ["phone", "Phone"],
  ["location", "Location"],
  ["preferred_role", "Role"],
  ["current_company", "Company"],
  ["total_experience", "Total Experience (yrs)"],
  ["relevant_experience", "Relevant Experience (yrs)"],
  ["linkedin_url", "LinkedIn"],
  ["github_url", "GitHub"],
  ["portfolio_url", "Portfolio"],
  ["current_ctc", "Current CTC"],
  ["expected_ctc", "Expected CTC"],
  ["notice_period", "Notice Period"],
  ["availability", "Availability"],
  ["work_mode", "Work Mode"],
];

export default function CandidateDetailPage() {
  const { id } = useParams();
  const router = useRouter();
  const searchParams = useSearchParams();
  const [candidate, setCandidate] = useState<Candidate | null>(null);
  const [form, setForm] = useState<Partial<Candidate>>({});
  const [editing, setEditing] = useState(false);
  const [saving, setSaving] = useState(false);
  const [parsing, setParsing] = useState(false);
  const [interactions, setInteractions] = useState<Interaction[]>([]);
  const [note, setNote] = useState("");
  const [newSkill, setNewSkill] = useState("");
  const [newTool, setNewTool] = useState("");
  const [followupDate, setFollowupDate] = useState("");
  const [followupTime, setFollowupTime] = useState("");
  const [followupNote, setFollowupNote] = useState("");
  const [showEmail, setShowEmail] = useState(false);
  const [emailSubject, setEmailSubject] = useState("");
  const [emailBody, setEmailBody] = useState("");
  const [sendingEmail, setSendingEmail] = useState(false);

  const load = useCallback(async () => {
    try {
      const [cRes, iRes] = await Promise.all([
        candidatesApi.get(Number(id)),
        operationsApi.getInteractions(Number(id)),
      ]);
      setCandidate(cRes.data);
      setForm(cRes.data);
      setInteractions(iRes.data);
    } catch {
      toast.error("Failed to load candidate");
    }
  }, [id]);

  useEffect(() => {
    load();
    if (searchParams.get("edit") === "true") {
      setEditing(true);
    }
  }, [load, searchParams]);

  const updateField = useCallback((key: keyof Candidate, value: string | number) => {
    setForm((f) => ({ ...f, [key]: value }));
  }, []);

  const saveProfile = useCallback(async () => {
    setSaving(true);
    try {
      const skillNames = candidate?.skills?.map((s) => s.name) || [];
      await candidatesApi.update(Number(id), {
        full_name: form.full_name,
        email: form.email,
        phone: form.phone,
        location: form.location,
        preferred_role: form.preferred_role,
        total_experience: form.total_experience ? Number(form.total_experience) : undefined,
        relevant_experience: form.relevant_experience ? Number(form.relevant_experience) : undefined,
        current_company: form.current_company,
        linkedin_url: form.linkedin_url,
        github_url: form.github_url,
        portfolio_url: form.portfolio_url,
        notes: form.notes,
        expected_ctc: form.expected_ctc ? Number(form.expected_ctc) : undefined,
        current_ctc: form.current_ctc ? Number(form.current_ctc) : undefined,
        notice_period: form.notice_period,
        availability: form.availability,
        work_mode: form.work_mode || undefined,
        skills: skillNames,
        tools: form.tools || [],
      });
      toast.success("Profile saved");
      setEditing(false);
      load();
    } catch {
      toast.error("Save failed");
    } finally {
      setSaving(false);
    }
  }, [id, candidate, form, load]);

  const reparseResume = useCallback(async () => {
    setParsing(true);
    try {
      const res = await candidatesApi.reparse(Number(id));
      setCandidate(res.data);
      setForm(res.data);
      toast.success("Resume re-parsed with Gemini \u2014 skills & tools updated");
    } catch {
      toast.error("Re-parse failed. Ensure GEMINI_API_KEY is set.");
    } finally {
      setParsing(false);
    }
  }, [id]);

  const addSkill = useCallback(() => {
    if (!newSkill.trim() || !candidate) return;
    const skills = [...(candidate.skills || []), { id: Date.now(), name: newSkill.trim() }];
    setCandidate({ ...candidate, skills });
    setForm((f) => ({ ...f, skills }));
    setNewSkill("");
  }, [newSkill, candidate]);

  const removeSkill = useCallback((name: string) => {
    if (!candidate) return;
    setCandidate({ ...candidate, skills: candidate.skills.filter((s) => s.name !== name) });
  }, [candidate]);

  const addTool = useCallback(() => {
    if (!newTool.trim()) return;
    const tools = [...(form.tools || []), newTool.trim()];
    setForm((f) => ({ ...f, tools }));
    setCandidate((c) => (c ? { ...c, tools } : c));
    setNewTool("");
  }, [newTool, form.tools]);

  const removeTool = useCallback((t: string) => {
    setForm((f) => ({ ...f, tools: (f.tools || []).filter((x) => x !== t) }));
    setCandidate((c) => (c ? { ...c, tools: (c.tools || []).filter((x) => x !== t) } : c));
  }, []);

  const updateStatus = useCallback(async (status: string) => {
    setCandidate((c) => c ? { ...c, status } : c);
    try {
      await candidatesApi.updateStatus(Number(id), status);
      toast.success(`Status: ${status.replace("_", " ")}`);
    } catch {
      toast.error("Status update failed");
      load();
    }
  }, [id, load]);

  const addNote = useCallback(async () => {
    if (!note.trim()) return;
    const newNote: Interaction = {
      id: Date.now(),
      interaction_type: "note",
      comments: note.trim(),
      interaction_date: new Date().toISOString().split("T")[0],
      recruiter_name: undefined,
    };
    setInteractions((prev) => [newNote, ...prev]);
    setNote("");
    try {
      await operationsApi.addInteraction(Number(id), { interaction_type: "note", comments: note.trim() });
      toast.success("Note added");
    } catch {
      toast.error("Failed to add note");
      load();
    }
  }, [id, note, load]);

  const scheduleFollowup = useCallback(async () => {
    if (!followupDate) {
      toast.error("Select a follow-up date");
      return;
    }
    try {
      await operationsApi.createFollowup(Number(id), {
        follow_up_date: followupDate,
        follow_up_time: followupTime || null,
        reminder_note: followupNote,
      });
      toast.success("Reminder scheduled \u2014 email sent via Brevo if configured");
      setFollowupDate("");
      setFollowupTime("");
      setFollowupNote("");
    } catch {
      toast.error("Failed to schedule reminder");
    }
  }, [id, followupDate, followupTime, followupNote]);

  const sendEmail = useCallback(async () => {
    if (!emailSubject.trim() || !emailBody.trim()) {
      toast.error("Subject and body are required");
      return;
    }
    if (!candidate?.email) {
      toast.error("Candidate has no email address");
      return;
    }
    setSendingEmail(true);
    try {
      await operationsApi.sendEmail({
        candidate_ids: [Number(id)],
        subject: emailSubject,
        body: emailBody,
      });
      toast.success("Email sent to candidate");
      setShowEmail(false);
      setEmailSubject("");
      setEmailBody("");
    } catch {
      toast.error("Failed to send email");
    } finally {
      setSendingEmail(false);
    }
  }, [id, candidate, emailSubject, emailBody]);

  if (!candidate) {
    return (
      <div className="flex h-64 items-center justify-center">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent" />
      </div>
    );
  }

  const toggleEdit = () => {
    if (editing) {
      saveProfile();
    } else {
      setEditing(true);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">{candidate.full_name}</h1>
          <p className="text-muted-foreground">{candidate.preferred_role || "No role"}</p>
          <div className="mt-1 flex items-center gap-3 text-xs text-muted-foreground">
            <Badge status={candidate.status} />
            {candidate.created_at && <span>Uploaded {formatDateTime(candidate.created_at)}</span>}
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          {candidate.email && (
            <Button size="sm" variant="outline" onClick={() => setShowEmail(true)}>
              <Mail className="h-4 w-4 mr-1" /> Email
            </Button>
          )}
          {candidate.resume_id && (
            <Button size="sm" variant="outline" onClick={reparseResume} disabled={parsing}>
              <Sparkles className="h-4 w-4 mr-1" />
              {parsing ? "Parsing\u2026" : "Re-parse"}
            </Button>
          )}
          <Button size="sm" variant="outline" onClick={toggleEdit} disabled={saving}>
            <Save className="h-4 w-4 mr-1" />
            {editing ? (saving ? "Saving\u2026" : "Save") : "Edit"}
          </Button>
          <Button size="sm" variant="outline" onClick={() => updateStatus("interested")}>
            <Star className="h-4 w-4 mr-1" /> Interested
          </Button>
          <Button size="sm" variant="outline" onClick={() => updateStatus("in_progress")}>
            <Clock className="h-4 w-4 mr-1" /> In Progress
          </Button>
          <Button size="sm" variant="outline" onClick={() => updateStatus("completed")}>
            <CheckCircle className="h-4 w-4 mr-1" /> Done
          </Button>
          <Button size="sm" variant="destructive" onClick={() => updateStatus("rejected")}>
            <XCircle className="h-4 w-4 mr-1" /> Reject
          </Button>
        </div>
      </div>

      {/* Email Modal */}
      {showEmail && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40" onClick={() => setShowEmail(false)}>
          <div className="w-full max-w-lg rounded-xl bg-white p-6 shadow-xl" onClick={(e) => e.stopPropagation()}>
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-lg font-semibold flex items-center gap-2">
                <Send className="h-5 w-5 text-primary" />
                Email to {candidate.full_name}
              </h2>
              <button onClick={() => setShowEmail(false)} className="text-gray-400 hover:text-gray-600">
                <X className="h-5 w-5" />
              </button>
            </div>
            <p className="mb-4 text-xs text-muted-foreground">To: {candidate.email}</p>
            <div className="space-y-3">
              <Input
                placeholder="Subject"
                value={emailSubject}
                onChange={(e) => setEmailSubject(e.target.value)}
              />
              <Textarea
                placeholder="Write your message..."
                className="min-h-[160px]"
                value={emailBody}
                onChange={(e) => setEmailBody(e.target.value)}
              />
              <div className="flex justify-end gap-2">
                <Button variant="outline" onClick={() => setShowEmail(false)}>Cancel</Button>
                <Button onClick={sendEmail} disabled={sendingEmail}>
                  {sendingEmail ? "Sending..." : <><Send className="h-4 w-4 mr-1" /> Send</>}
                </Button>
              </div>
            </div>
          </div>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2 space-y-6">
          <Card>
            <CardHeader><CardTitle>Profile {editing && "(editing)"}</CardTitle></CardHeader>
            <CardContent className="grid gap-4 sm:grid-cols-2">
              {profileFields.map(([key, label]) => (
                <div key={key}>
                  <label className="text-xs text-muted-foreground">{label}</label>
                  {editing ? (
                    key === "work_mode" ? (
                      <select
                        className="mt-1 flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background file:border-0 file:bg-transparent file:text-sm file:font-medium placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
                        value={String(form[key] ?? "")}
                        onChange={(e) => updateField(key, e.target.value)}
                      >
                        <option value="">Select Work Mode</option>
                        <option value="online">Online</option>
                        <option value="hybrid">Hybrid</option>
                        <option value="offline">Offline</option>
                      </select>
                    ) : (
                      <Input
                        className="mt-1"
                        value={String(form[key as keyof Candidate] ?? "")}
                        onChange={(e) => updateField(key as keyof Candidate, e.target.value)}
                      />
                    )
                  ) : (
                    <p className="text-sm font-medium mt-0.5">
                      {key === "work_mode" && candidate[key]
                        ? (candidate[key] as string).toUpperCase()
                        : String(candidate[key as keyof Candidate] ?? "\u2014")}
                    </p>
                  )}
                </div>
              ))}
            </CardContent>
          </Card>

          <Card>
            <CardHeader><CardTitle>Skills & Tools</CardTitle></CardHeader>
            <CardContent className="space-y-4">
              <div>
                <p className="text-xs font-medium text-muted-foreground mb-2">Skills</p>
                <div className="flex flex-wrap gap-2">
                  {candidate.skills?.map((s) => (
                    <span key={s.id} className="inline-flex items-center gap-1 rounded-full bg-primary/10 px-3 py-1 text-sm text-primary">
                      {s.name}
                      {editing && (
                        <button type="button" onClick={() => removeSkill(s.name)}><X className="h-3 w-3" /></button>
                      )}
                    </span>
                  ))}
                </div>
                {editing && (
                  <div className="flex gap-2 mt-2">
                    <Input placeholder="Add skill" value={newSkill} onChange={(e) => setNewSkill(e.target.value)} />
                    <Button type="button" size="sm" onClick={addSkill}><Plus className="h-4 w-4" /></Button>
                  </div>
                )}
              </div>
              <div>
                <p className="text-xs font-medium text-muted-foreground mb-2">Tools</p>
                <div className="flex flex-wrap gap-2">
                  {(form.tools || candidate.tools || []).map((t) => (
                    <span key={t} className="inline-flex items-center gap-1 rounded-full bg-purple-100 px-3 py-1 text-sm text-purple-700">
                      {t}
                      {editing && (
                        <button type="button" onClick={() => removeTool(t)}><X className="h-3 w-3" /></button>
                      )}
                    </span>
                  ))}
                </div>
                {editing && (
                  <div className="flex gap-2 mt-2">
                    <Input placeholder="Add tool" value={newTool} onChange={(e) => setNewTool(e.target.value)} />
                    <Button type="button" size="sm" onClick={addTool}><Plus className="h-4 w-4" /></Button>
                  </div>
                )}
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader><CardTitle>Timeline</CardTitle></CardHeader>
            <CardContent>
              <div className="flex gap-2 mb-4">
                <Textarea placeholder="Add note\u2026" value={note} onChange={(e) => setNote(e.target.value)} className="min-h-[60px]" />
                <Button onClick={addNote} className="shrink-0"><MessageSquare className="h-4 w-4" /></Button>
              </div>
              <div className="space-y-3">
                {interactions.map((i) => (
                  <div key={i.id} className="border-l-2 border-primary/30 pl-4 py-1">
                    <span className="text-xs font-medium uppercase text-primary">{i.interaction_type}</span>
                    <p className="text-sm mt-1">{i.comments}</p>
                    <p className="text-xs text-muted-foreground">{i.interaction_date} \u00B7 {i.recruiter_name}</p>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </div>

        <div className="space-y-6">
          <Card>
            <CardHeader><CardTitle>Schedule Reminder</CardTitle></CardHeader>
            <CardContent className="space-y-3">
              <Input type="date" value={followupDate} onChange={(e) => setFollowupDate(e.target.value)} />
              <Input type="time" value={followupTime} onChange={(e) => setFollowupTime(e.target.value)} />
              <Textarea placeholder="Reminder note (sent via Brevo email)" value={followupNote} onChange={(e) => setFollowupNote(e.target.value)} />
              <Button className="w-full" onClick={scheduleFollowup}>
                <Calendar className="h-4 w-4 mr-1" /> Schedule
              </Button>
              <Link href="/reminders" className="block text-center text-sm text-primary hover:underline">
                View all reminders \u2192
              </Link>
            </CardContent>
          </Card>

          {!editing && (
            <Card>
              <CardContent className="p-4 space-y-2 text-sm">
                {candidate.email && <p className="flex items-center gap-2"><Mail className="h-4 w-4" />{candidate.email}</p>}
                {candidate.phone && <p className="flex items-center gap-2"><Phone className="h-4 w-4" />{candidate.phone}</p>}
                {candidate.location && <p className="flex items-center gap-2"><MapPin className="h-4 w-4" />{candidate.location}</p>}
              </CardContent>
            </Card>
          )}

          <Button variant="outline" className="w-full" onClick={() => router.push("/candidates")}>
            Back to list
          </Button>
        </div>
      </div>
    </div>
  );
}