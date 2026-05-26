"use client";

import { useCallback, useState, useRef, useEffect } from "react";
import { useRouter } from "next/navigation";
import { useDropzone } from "react-dropzone";
import { Upload, FileText, CheckCircle, Loader2, Sparkles, Clock, ArrowRight, ChevronDown, ChevronUp } from "lucide-react";
import { toast } from "sonner";
import { candidatesApi } from "@/services/api";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

interface UploadResult {
  file: string;
  resume_id?: number;
  candidate_id?: number;
  parsed_skills?: string[];
  parsed_tools?: string[];
  parsed_name?: string;
  parsed_email?: string;
  parsed_phone?: string;
  parsed_location?: string;
  parsed_role?: string;
  parsed_experience?: number;
  parsed_ctc?: number;
  parsed_notice_period?: string;
  parsed_work_mode?: string;
  parsed_education?: string[];
  parsed_companies?: string[];
  done: boolean;
  failed?: boolean;
  error_message?: string;
}

export default function UploadPage() {
  const router = useRouter();
  const [uploading, setUploading] = useState(false);
  const [results, setResults] = useState<UploadResult[]>([]);
  const [expandedIndices, setExpandedIndices] = useState<Set<number>>(new Set());
  const activePolling = useRef<Set<number>>(new Set());

  const toggleExpand = (idx: number) => {
    setExpandedIndices((prev) => {
      const next = new Set(prev);
      if (next.has(idx)) {
        next.delete(idx);
      } else {
        next.add(idx);
      }
      return next;
    });
  };

  const startPolling = useCallback((resumeId: number) => {
    if (activePolling.current.has(resumeId)) return;
    activePolling.current.add(resumeId);
    const poll = async () => {
      try {
        const res = await candidatesApi.getResumeStatus(resumeId);
        const d = res.data;
        if (d.parsing_status === "completed" || d.parsing_status === "failed") {
          activePolling.current.delete(resumeId);
          setResults((prev) =>
            prev.map((r) =>
              r.resume_id === resumeId
                ? {
                    ...r,
                    done: true,
                    failed: d.parsing_status === "failed",
                    candidate_id: d.candidate_id,
                    error_message: d.error_message,
                    parsed_skills: d.parsed_skills || [],
                    parsed_tools: d.parsed_tools || [],
                    parsed_name: d.parsed_name,
                    parsed_email: d.parsed_email,
                    parsed_phone: d.parsed_phone,
                    parsed_location: d.parsed_location,
                    parsed_role: d.parsed_role,
                    parsed_experience: d.parsed_experience,
                    parsed_ctc: d.parsed_ctc,
                    parsed_notice_period: d.parsed_notice_period,
                    parsed_work_mode: d.parsed_work_mode,
                    parsed_education: d.parsed_education || [],
                    parsed_companies: d.parsed_companies || [],
                  }
                : r
            )
          );
          if (d.candidate_id) {
            toast.success(`Parsed: ${d.parsed_name || "Candidate"} · ${d.parsed_skills?.length || 0} skills`);
          } else if (d.parsing_status === "failed" && d.error_message && d.error_message.includes("already exists")) {
            toast.error(d.error_message);
          } else {
            toast.error("Failed to parse resume");
          }
        } else {
          setTimeout(poll, 1500);
        }
      } catch {
        activePolling.current.delete(resumeId);
        setResults((prev) =>
          prev.map((r) => (r.resume_id === resumeId ? { ...r, done: true, failed: true, error_message: "Network or parse failure" } : r))
        );
      }
    };
    setTimeout(poll, 1500);
  }, []);

  useEffect(() => {
    return () => { activePolling.current.clear(); };
  }, []);

  const onDropRejected = useCallback((fileRejections: any[]) => {
    if (fileRejections.length > 0) {
      toast.error("Maximum 10 files allowed. Only PDF, Word, or JPG/PNG image formats.");
    }
  }, []);

  const onDrop = useCallback(async (acceptedFiles: File[]) => {
    if (!acceptedFiles.length) return;
    if (acceptedFiles.length > 10) {
      toast.error("Maximum 10 files can be uploaded at a time.");
      return;
    }
    setUploading(true);

    const uploadPromises = acceptedFiles.map(async (file) => {
      try {
        const res = await candidatesApi.upload(file);
        const d = res.data;
        const result: UploadResult = {
          file: file.name,
          resume_id: d.id,
          done: false,
        };
        setResults((prev) => [...prev, result]);
        startPolling(d.id);
      } catch {
        setResults((prev) => [...prev, { file: file.name, done: true, failed: true }]);
        toast.error(`Upload failed: ${file.name}`);
      }
    });

    await Promise.all(uploadPromises);
    setUploading(false);
  }, [startPolling]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    onDropRejected,
    accept: {
      "application/pdf": [".pdf"],
      "application/msword": [".doc"],
      "application/vnd.openxmlformats-officedocument.wordprocessingml.document": [".docx"],
      "image/jpeg": [".jpg", ".jpeg"],
      "image/png": [".png"],
    },
    multiple: true,
    maxFiles: 10,
    disabled: uploading,
  });

  const doneCount = results.filter((r) => r.done).length;
  const allDone = results.length > 0 && doneCount === results.length;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Upload Resume</h1>
        <p className="text-muted-foreground flex items-center gap-2">
          <Sparkles className="h-4 w-4 text-primary" />
          Instant upload — Gemini AI parses in background
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Resume Upload (Max 10 files)</CardTitle>
          <CardDescription>PDF, DOC, DOCX, JPG, PNG</CardDescription>
        </CardHeader>
        <CardContent>
          <div
            {...getRootProps()}
            className={cn(
              "flex flex-col items-center justify-center rounded-lg border-2 border-dashed p-12 transition-colors cursor-pointer",
              isDragActive ? "border-primary bg-primary/5" : "border-gray-200 hover:border-primary/50",
              uploading && "pointer-events-none opacity-70"
            )}
          >
            <input {...getInputProps()} />
            <Upload className="h-12 w-12 text-gray-400" />
            <p className="mt-4 text-lg font-medium">Drop resumes here or click to browse</p>
          </div>
        </CardContent>
      </Card>

      {results.length > 0 && (
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-4">
            <div>
              <CardTitle>Results</CardTitle>
              <CardDescription>
                {!allDone ? "Parsing in background..." : "All files processed successfully"}
              </CardDescription>
            </div>
            {allDone && (
              <Button
                variant="outline"
                onClick={() => router.push("/candidates")}
                className="flex items-center gap-2"
              >
                View All Candidates
                <ArrowRight className="h-4 w-4" />
              </Button>
            )}
          </CardHeader>
          <CardContent className="space-y-3 pb-6">
            {results.map((r, i) => {
              const isExpanded = expandedIndices.has(i);
              return (
                <div key={i} className="rounded-lg border p-4 hover:border-primary/20 transition-all duration-200">
                  <div
                    className={cn(
                      "flex items-center gap-3",
                      r.done && !r.failed ? "cursor-pointer select-none" : ""
                    )}
                    onClick={() => r.done && !r.failed && toggleExpand(i)}
                  >
                    <FileText className="h-5 w-5 text-gray-400" />
                    <div className="flex-1 min-w-0">
                      <p className="font-medium truncate">{r.parsed_name || r.file}</p>
                      <p className="text-xs text-muted-foreground truncate">{r.file}</p>
                    </div>
                    {!r.done ? (
                      <div className="flex items-center gap-2 text-sm text-muted-foreground">
                        <Loader2 className="h-4 w-4 animate-spin text-primary" />
                        Parsing...
                      </div>
                    ) : r.failed ? (
                      <span className={cn(
                        "text-xs font-semibold px-2 py-1 rounded",
                        r.error_message && r.error_message.includes("already exists")
                          ? "text-amber-700 bg-amber-50"
                          : "text-red-500 bg-red-50"
                      )}>
                        {r.error_message && r.error_message.includes("already exists") ? "Already Exists" : "Failed"}
                      </span>
                    ) : (
                      <div className="flex items-center gap-2">
                        <span className="flex items-center gap-1.5 text-xs font-semibold text-green-700 bg-green-50 px-2 py-1 rounded">
                          <CheckCircle className="h-4 w-4 text-green-600" />
                          Ready
                        </span>
                        {r.candidate_id && (
                          <Button
                            size="sm"
                            variant="ghost"
                            onClick={(e) => {
                              e.stopPropagation();
                              router.push(`/candidates/${r.candidate_id}?edit=true`);
                            }}
                            className="text-primary hover:text-primary/80 font-semibold text-xs px-2 py-1 h-auto flex items-center gap-1"
                          >
                            View Profile
                            <ArrowRight className="h-3.5 w-3.5" />
                          </Button>
                        )}
                        {isExpanded ? (
                          <ChevronUp className="h-5 w-5 text-gray-400 shrink-0" />
                        ) : (
                          <ChevronDown className="h-5 w-5 text-gray-400 shrink-0" />
                        )}
                      </div>
                    )}
                  </div>

                  {r.done && !r.failed && (r.parsed_skills?.length || r.parsed_tools?.length) ? (
                    <div className="mt-3 flex flex-wrap gap-1">
                      {r.parsed_skills?.slice(0, 8).map((s) => (
                        <span key={s} className="rounded bg-blue-50 px-2 py-0.5 text-xs text-blue-700 font-medium">{s}</span>
                      ))}
                      {r.parsed_tools?.slice(0, 8).map((t) => (
                        <span key={t} className="rounded bg-purple-50 px-2 py-0.5 text-xs text-purple-700 font-medium">{t}</span>
                      ))}
                    </div>
                  ) : null}

                  {r.done && !r.failed && isExpanded && (
                    <div className="mt-4 border-t pt-4 space-y-4">
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
                        {r.parsed_email && (
                          <div>
                            <span className="text-xs font-semibold text-gray-500 uppercase tracking-wider block">Email</span>
                            <span className="font-medium text-gray-900">{r.parsed_email}</span>
                          </div>
                        )}
                        {r.parsed_phone && (
                          <div>
                            <span className="text-xs font-semibold text-gray-500 uppercase tracking-wider block">Phone</span>
                            <span className="font-medium text-gray-900">{r.parsed_phone}</span>
                          </div>
                        )}
                        {r.parsed_location && (
                          <div>
                            <span className="text-xs font-semibold text-gray-500 uppercase tracking-wider block">Location</span>
                            <span className="font-medium text-gray-900">{r.parsed_location}</span>
                          </div>
                        )}
                        {r.parsed_role && (
                          <div>
                            <span className="text-xs font-semibold text-gray-500 uppercase tracking-wider block">Preferred Role</span>
                            <span className="font-medium text-gray-900">{r.parsed_role}</span>
                          </div>
                        )}
                        {r.parsed_experience !== undefined && r.parsed_experience > 0 && (
                          <div>
                            <span className="text-xs font-semibold text-gray-500 uppercase tracking-wider block">Total Experience</span>
                            <span className="font-medium text-gray-900">{r.parsed_experience} years</span>
                          </div>
                        )}
                        {r.parsed_ctc !== undefined && r.parsed_ctc !== null && (
                          <div>
                            <span className="text-xs font-semibold text-gray-500 uppercase tracking-wider block">Expected CTC</span>
                            <span className="font-medium text-gray-900">{r.parsed_ctc.toLocaleString()}</span>
                          </div>
                        )}
                        {r.parsed_notice_period && (
                          <div>
                            <span className="text-xs font-semibold text-gray-500 uppercase tracking-wider block">Notice Period</span>
                            <span className="font-medium text-gray-900">{r.parsed_notice_period}</span>
                          </div>
                        )}
                        {r.parsed_work_mode && (
                          <div>
                            <span className="text-xs font-semibold text-gray-500 uppercase tracking-wider block">Work Mode</span>
                            <span className="font-medium text-gray-900 capitalize">{r.parsed_work_mode}</span>
                          </div>
                        )}
                      </div>

                      {r.parsed_education?.length ? (
                        <div>
                          <span className="text-xs font-semibold text-gray-500 uppercase tracking-wider block mb-1">Education</span>
                          <div className="space-y-1">
                            {r.parsed_education.map((edu, idx) => (
                              <p key={idx} className="text-sm text-gray-700 font-medium">• {edu}</p>
                            ))}
                          </div>
                        </div>
                      ) : null}

                      {r.parsed_companies?.length ? (
                        <div>
                          <span className="text-xs font-semibold text-gray-500 uppercase tracking-wider block mb-1">Work History</span>
                          <div className="space-y-1">
                            {r.parsed_companies.map((company, idx) => (
                              <p key={idx} className="text-sm text-gray-700 font-medium">• {company}</p>
                            ))}
                          </div>
                        </div>
                      ) : null}

                      {r.candidate_id && (
                        <div className="mt-3 flex items-center justify-between border-t pt-3">
                          <span className="text-xs text-muted-foreground flex items-center gap-1.5">
                            <Sparkles className="h-3.5 w-3.5 text-amber-500" />
                            Parsed successfully
                          </span>
                          <Button
                            size="sm"
                            onClick={(e) => {
                              e.stopPropagation();
                              router.push(`/candidates/${r.candidate_id}?edit=true`);
                            }}
                            className="flex items-center gap-1.5"
                          >
                            Visit Profile
                            <ArrowRight className="h-3.5 w-3.5" />
                          </Button>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              );
            })}
          </CardContent>
        </Card>
      )}
    </div>
  );
}