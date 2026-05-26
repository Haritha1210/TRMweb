"use client";

import { useEffect, useState, useCallback, useRef } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Search, Filter, Download, ChevronLeft, ChevronRight } from "lucide-react";
import { toast } from "sonner";
import { candidatesApi, operationsApi } from "@/services/api";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";

import { formatDate, formatDateTime } from "@/lib/utils";

interface Candidate {
  id: number;
  full_name: string;
  email?: string;
  phone?: string;
  location?: string;
  preferred_role?: string;
  total_experience?: number;
  status: string;
  skills: { name: string }[];
  created_at: string;
}

let cachedData: { items: Candidate[]; total: number; page: number; filters: string } | null = null;

export default function CandidatesPage() {
  const searchParams = useSearchParams();
  const [candidates, setCandidates] = useState<Candidate[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [fetching, setFetching] = useState(false);
  const [search, setSearch] = useState(searchParams.get("search") || "");
  const [status, setStatus] = useState(searchParams.get("status") || "");
  const [role, setRole] = useState("");
  const [location, setLocation] = useState("");
  const [minExperience, setMinExperience] = useState("");

  const pageSize = 20;

  const fetchCandidates = useCallback(async (p: number, s: string, q: string, r: string, l: string, me: string) => {
    setFetching(true);
    try {
      const params: Record<string, unknown> = { page: p, page_size: pageSize };
      if (q) params.search = q;
      if (s) params.status = s;
      if (r) params.role = r;
      if (l) params.location = l;
      if (me) params.min_experience = parseFloat(me);

      const res = await candidatesApi.list(params);
      const items = res.data.items;
      const tot = res.data.total;
      setCandidates(items);
      setTotal(tot);
      cachedData = { items, total: tot, page: p, filters: `${s}|${q}|${r}|${l}|${me}` };
    } catch {
      toast.error("Failed to load candidates");
    } finally {
      setFetching(false);
    }
  }, []);

  useEffect(() => {
    // Invalidate cache on mount to ensure fresh candidates are shown when navigating to this page
    cachedData = null;
  }, []);

  useEffect(() => {
    const filterKey = `${status}|${search}|${role}|${location}|${minExperience}`;
    if (cachedData && cachedData.page === page && cachedData.filters === filterKey) {
      setCandidates(cachedData.items);
      setTotal(cachedData.total);
      return;
    }
    fetchCandidates(page, status, search, role, location, minExperience);
  }, [page, status, fetchCandidates]);

  const handleFilter = useCallback(() => {
    setPage(1);
  }, []);

  const handleExport = async (format: string) => {
    try {
      const res = await operationsApi.export({ status: status || undefined, format });
      const blob = new Blob([res.data]);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `candidates.${format === "excel" ? "xlsx" : format}`;
      a.click();
      toast.success("Export downloaded");
    } catch {
      toast.error("Export failed");
    }
  };

  const totalPages = Math.ceil(total / pageSize);

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Candidates</h1>
          <p className="text-muted-foreground">{total} profiles found</p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" size="sm" onClick={() => handleExport("csv")}>
            <Download className="h-4 w-4 mr-1" /> CSV
          </Button>
          <Button variant="outline" size="sm" onClick={() => handleExport("excel")}>
            <Download className="h-4 w-4 mr-1" /> Excel
          </Button>
        </div>
      </div>

      <Card>
        <CardContent className="p-4">
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
            <div className="lg:col-span-2 relative">
              <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400" />
              <Input
                placeholder="Search name, email, role..."
                className="pl-9"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && handleFilter()}
              />
            </div>
            <Select value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }}>
              <option value="">All Status</option>
              <option value="new">New</option>
              <option value="contacted">Contacted</option>
              <option value="in_progress">In Progress</option>
              <option value="interested">Interested</option>
              <option value="completed">Completed</option>
              <option value="rejected">Rejected</option>
            </Select>
            <Input placeholder="Role" value={role} onChange={(e) => setRole(e.target.value)} />
            <Input placeholder="Location" value={location} onChange={(e) => setLocation(e.target.value)} />
            <Button onClick={handleFilter}><Filter className="h-4 w-4 mr-1" /> Filter</Button>
          </div>
        </CardContent>
      </Card>

      <Card>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b bg-gray-50/80">
                <th className="px-4 py-3 text-left font-medium text-gray-600">Name</th>
                <th className="px-4 py-3 text-left font-medium text-gray-600">Role</th>
                <th className="px-4 py-3 text-left font-medium text-gray-600">Location</th>
                <th className="px-4 py-3 text-left font-medium text-gray-600">Uploaded</th>
                <th className="px-4 py-3 text-left font-medium text-gray-600">Skills</th>
                <th className="px-4 py-3 text-left font-medium text-gray-600">Status</th>
              </tr>
            </thead>
            <tbody>
              {candidates.length === 0 && !fetching ? (
                <tr><td colSpan={6} className="px-4 py-8 text-center text-muted-foreground">No candidates found</td></tr>
              ) : (
                candidates.map((c) => (
                  <tr key={c.id} className="border-b hover:bg-gray-50/50">
                    <td className="px-4 py-3">
                      <Link href={`/candidates/${c.id}`} className="font-medium text-primary hover:underline">
                        {c.full_name}
                      </Link>
                      {c.email && <p className="text-xs text-muted-foreground">{c.email}</p>}
                    </td>
                    <td className="px-4 py-3">{c.preferred_role || "\u2014"}</td>
                    <td className="px-4 py-3">{c.location || "\u2014"}</td>
                    <td className="px-4 py-3 text-xs text-muted-foreground">{c.created_at ? formatDateTime(c.created_at) : "\u2014"}</td>
                    <td className="px-4 py-3">
                      <div className="flex flex-wrap gap-1">
                        {c.skills?.slice(0, 3).map((s) => (
                          <span key={s.name} className="rounded bg-gray-100 px-1.5 py-0.5 text-xs">{s.name}</span>
                        ))}
                        {(c.skills?.length || 0) > 3 && (
                          <span className="text-xs text-muted-foreground">+{c.skills.length - 3}</span>
                        )}
                      </div>
                    </td>
                    <td className="px-4 py-3"><Badge status={c.status} /></td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
        {fetching && candidates.length > 0 && (
          <div className="flex items-center justify-center border-t px-4 py-2">
            <div className="flex items-center gap-2 text-sm text-muted-foreground">
              <div className="h-3 w-3 animate-spin rounded-full border-2 border-primary border-t-transparent" />
              Refreshing...
            </div>
          </div>
        )}

        {totalPages > 1 && (
          <div className="flex items-center justify-between border-t px-4 py-3">
            <p className="text-sm text-muted-foreground">Page {page} of {totalPages}</p>
            <div className="flex gap-2">
              <Button variant="outline" size="sm" disabled={page <= 1} onClick={() => setPage(page - 1)}>
                <ChevronLeft className="h-4 w-4" />
              </Button>
              <Button variant="outline" size="sm" disabled={page >= totalPages} onClick={() => setPage(page + 1)}>
                <ChevronRight className="h-4 w-4" />
              </Button>
            </div>
          </div>
        )}
      </Card>
    </div>
  );
}