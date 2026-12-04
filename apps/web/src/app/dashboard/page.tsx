"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Upload, Briefcase, BarChart3, Bell, Play } from "lucide-react";
import { Navbar } from "@/components/Navbar";
import { apiFetch, getToken } from "@/lib/api";

interface Overview {
  total_interviews: number;
  completed_interviews: number;
  avg_score: number;
  total_evaluations: number;
}

interface Company {
  id: string;
  name: string;
  industry: string;
  tech_stack: string[];
}

export default function DashboardPage() {
  const router = useRouter();
  const [overview, setOverview] = useState<Overview | null>(null);
  const [companies, setCompanies] = useState<Company[]>([]);
  const [parsedSkills, setParsedSkills] = useState<string[]>([]);
  const [uploadStatus, setUploadStatus] = useState<string>("");
  const [unreadCount, setUnreadCount] = useState<number>(0);

  useEffect(() => {
    if (!getToken()) {
      router.push("/");
      return;
    }
    apiFetch<Overview>("analytics", "/v1/analytics/overview")
      .then(setOverview)
      .catch(() => {});
    apiFetch<{ companies: Company[] }>("companies", "/v1/companies")
      .then((d) => setCompanies(d.companies || []))
      .catch(() => {});
    apiFetch<{ unread_count: number }>("notifications", "/v1/notifications")
      .then((d) => setUnreadCount(d.unread_count || 0))
      .catch(() => {});
  }, [router]);

  async function handleResumeUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploadStatus("Uploading & parsing resume...");
    try {
      const form = new FormData();
      form.append("file", file);
      const res = await apiFetch<{ parsed: { skills: { name: string }[] } }>(
        "resume",
        "/api/v1/resume/upload",
        { method: "POST", body: form }
      );
      const skills = (res.parsed?.skills || []).map((s) => s.name);
      setParsedSkills(skills);
      setUploadStatus(`Parsed ${skills.length} skills from ${file.name}`);
    } catch (err) {
      setUploadStatus(err instanceof Error ? err.message : "Upload failed");
    }
  }

  return (
    <div className="min-h-screen bg-zinc-950">
      <Navbar />
      <main className="mx-auto max-w-6xl space-y-8 px-4 py-8">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-white">Candidate Dashboard</h1>
            <p className="text-sm text-zinc-400">
              Manage your resume, target roles, and interview readiness.
            </p>
          </div>
          <div className="flex items-center gap-3">
            <div className="flex items-center gap-2 rounded-lg border border-zinc-800 bg-zinc-900 px-3 py-2 text-xs text-zinc-300">
              <Bell className="h-4 w-4 text-indigo-400" />
              <span>{unreadCount} unread</span>
            </div>
            <button
              onClick={() => router.push("/interview")}
              className="flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-500"
            >
              <Play className="h-4 w-4" />
              Start AI Interview
            </button>
          </div>
        </div>

        <section className="grid gap-4 sm:grid-cols-4">
          <div className="rounded-xl border border-zinc-800 bg-zinc-900/60 p-4">
            <div className="text-xs text-zinc-400">Total Interviews</div>
            <div className="mt-1 text-2xl font-bold text-white">
              {overview?.total_interviews ?? 0}
            </div>
          </div>
          <div className="rounded-xl border border-zinc-800 bg-zinc-900/60 p-4">
            <div className="text-xs text-zinc-400">Completed</div>
            <div className="mt-1 text-2xl font-bold text-emerald-400">
              {overview?.completed_interviews ?? 0}
            </div>
          </div>
          <div className="rounded-xl border border-zinc-800 bg-zinc-900/60 p-4">
            <div className="text-xs text-zinc-400">Average Score</div>
            <div className="mt-1 text-2xl font-bold text-indigo-400">
              {overview?.avg_score ?? 0}%
            </div>
          </div>
          <div className="rounded-xl border border-zinc-800 bg-zinc-900/60 p-4">
            <div className="text-xs text-zinc-400">Evaluations</div>
            <div className="mt-1 text-2xl font-bold text-white">
              {overview?.total_evaluations ?? 0}
            </div>
          </div>
        </section>

        <section className="grid gap-6 lg:grid-cols-2">
          <div className="rounded-xl border border-zinc-800 bg-zinc-900/60 p-6 space-y-4">
            <div className="flex items-center gap-2 text-base font-semibold text-white">
              <Upload className="h-5 w-5 text-indigo-400" />
              Resume Intelligence
            </div>
            <p className="text-xs text-zinc-400">
              Upload a PDF, DOCX, TXT, or Markdown resume to extract structured skills and projects.
            </p>
            <input
              type="file"
              accept=".pdf,.docx,.doc,.txt,.md"
              onChange={handleResumeUpload}
              className="block w-full text-sm text-zinc-300 file:mr-4 file:rounded-lg file:border-0 file:bg-indigo-600 file:px-4 file:py-2 file:text-xs file:font-medium file:text-white hover:file:bg-indigo-500"
            />
            {uploadStatus && <p className="text-xs text-indigo-300">{uploadStatus}</p>}
            {parsedSkills.length > 0 && (
              <div className="flex flex-wrap gap-2 pt-2">
                {parsedSkills.map((s) => (
                  <span
                    key={s}
                    className="rounded-full border border-indigo-500/30 bg-indigo-500/10 px-2.5 py-0.5 text-xs text-indigo-300"
                  >
                    {s}
                  </span>
                ))}
              </div>
            )}
          </div>

          <div className="rounded-xl border border-zinc-800 bg-zinc-900/60 p-6 space-y-4">
            <div className="flex items-center gap-2 text-base font-semibold text-white">
              <Briefcase className="h-5 w-5 text-emerald-400" />
              Target Companies & Tech Stacks
            </div>
            {companies.length === 0 ? (
              <div className="flex items-center gap-2 text-xs text-zinc-400">
                <BarChart3 className="h-4 w-4" />
                No companies cataloged yet. Add target companies in the Admin console.
              </div>
            ) : (
              <ul className="space-y-2">
                {companies.map((c) => (
                  <li
                    key={c.id}
                    className="flex items-center justify-between rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-sm"
                  >
                    <span className="font-medium text-white">{c.name}</span>
                    <span className="text-xs text-zinc-400">{c.industry}</span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </section>
      </main>
    </div>
  );
}
