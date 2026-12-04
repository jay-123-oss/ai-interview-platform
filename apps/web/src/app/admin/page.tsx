"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Cpu, Plus } from "lucide-react";
import { Navbar } from "@/components/Navbar";
import { apiFetch, getToken } from "@/lib/api";

interface AgentItem {
  agent_id: string;
  name: string;
  version: string;
  host_service: string;
  purpose: string;
}

export default function AdminPage() {
  const router = useRouter();
  const [agents, setAgents] = useState<AgentItem[]>([]);
  const [companyName, setCompanyName] = useState("");
  const [industry, setIndustry] = useState("Cloud & AI");
  const [msg, setMsg] = useState("");

  useEffect(() => {
    if (!getToken()) {
      router.push("/");
      return;
    }
    apiFetch<{ agents: AgentItem[] }>("agents", "/agents")
      .then((d) => setAgents(d.agents || []))
      .catch(() => {});
  }, [router]);

  async function addCompany(e: React.FormEvent) {
    e.preventDefault();
    setMsg("");
    try {
      await apiFetch("companies", "/v1/companies", {
        method: "POST",
        body: JSON.stringify({ name: companyName, industry, tech_stack: ["Python", "PostgreSQL"] }),
      });
      setMsg(`Added company '${companyName}'`);
      setCompanyName("");
    } catch (err) {
      setMsg(err instanceof Error ? err.message : "Failed");
    }
  }

  return (
    <div className="min-h-screen bg-zinc-950">
      <Navbar />
      <main className="mx-auto max-w-6xl space-y-8 px-4 py-8">
        <div>
          <h1 className="text-2xl font-bold text-white">Platform Admin Console</h1>
          <p className="text-sm text-zinc-400">
            Inspect registered autonomous agents and manage target company knowledge.
          </p>
        </div>

        <section className="rounded-xl border border-zinc-800 bg-zinc-900/60 p-6 space-y-4">
          <div className="flex items-center gap-2 text-base font-semibold text-white">
            <Cpu className="h-5 w-5 text-indigo-400" />
            Registered Logical Agents ({agents.length})
          </div>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {agents.map((a) => (
              <div key={a.agent_id} className="rounded-lg border border-zinc-800 bg-zinc-950 p-3">
                <div className="text-sm font-medium text-white">{a.name}</div>
                <div className="text-xs text-indigo-400">
                  {a.agent_id} · {a.host_service} (v{a.version})
                </div>
                <div className="mt-1 text-xs text-zinc-400">{a.purpose}</div>
              </div>
            ))}
          </div>
        </section>

        <section className="rounded-xl border border-zinc-800 bg-zinc-900/60 p-6 space-y-4">
          <h2 className="text-base font-semibold text-white">Add Target Company</h2>
          <form onSubmit={addCompany} className="flex flex-wrap gap-3">
            <input
              required
              value={companyName}
              onChange={(e) => setCompanyName(e.target.value)}
              placeholder="Company name"
              className="rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-sm text-white"
            />
            <input
              value={industry}
              onChange={(e) => setIndustry(e.target.value)}
              placeholder="Industry"
              className="rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-sm text-white"
            />
            <button
              type="submit"
              className="flex items-center gap-1 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-500"
            >
              <Plus className="h-4 w-4" />
              Save Company
            </button>
          </form>
          {msg && <p className="text-xs text-emerald-400">{msg}</p>}
        </section>
      </main>
    </div>
  );
}
