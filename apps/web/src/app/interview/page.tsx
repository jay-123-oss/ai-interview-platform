"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { Bot, Mic, MicOff, Pause, Play, Send, Square, Volume2, VolumeX } from "lucide-react";
import { Navbar } from "@/components/Navbar";
import { apiFetch, getToken } from "@/lib/api";

interface Turn {
  speaker: "interviewer" | "candidate";
  content: string;
  difficulty?: string;
}

interface SpeechRecognitionEventLike {
  resultIndex: number;
  results: {
    length: number;
    [index: number]: {
      isFinal: boolean;
      0: { transcript: string };
    };
  };
}

interface SpeechRecognitionLike {
  continuous: boolean;
  interimResults: boolean;
  lang: string;
  onresult: ((ev: SpeechRecognitionEventLike) => void) | null;
  onerror: ((ev: { error: string }) => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
}

export default function InterviewPage() {
  const router = useRouter();
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [status, setStatus] = useState<string>("idle");
  const [difficulty, setDifficulty] = useState<string>("intermediate");
  const [jobRole, setJobRole] = useState("Senior Backend Engineer");
  const [interviewType, setInterviewType] = useState("technical");
  const [personality, setPersonality] = useState("balanced");
  const [turns, setTurns] = useState<Turn[]>([]);
  const [answer, setAnswer] = useState("");
  const [partialTranscript, setPartialTranscript] = useState("");
  const [micOn, setMicOn] = useState(false);
  const [voiceOutputOn, setVoiceOutputOn] = useState(true);
  const [aiSpeaking, setAiSpeaking] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const recognitionRef = useRef<SpeechRecognitionLike | null>(null);
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    if (!getToken()) router.push("/");
    return () => {
      recognitionRef.current?.stop();
      wsRef.current?.close();
      if (typeof window !== "undefined" && "speechSynthesis" in window) {
        window.speechSynthesis.cancel();
      }
    };
  }, [router]);

  const speakText = useCallback(
    (text: string) => {
      if (!voiceOutputOn || typeof window === "undefined" || !("speechSynthesis" in window)) {
        return;
      }
      window.speechSynthesis.cancel();
      const utter = new SpeechSynthesisUtterance(text);
      utter.rate = 1.02;
      utter.pitch = 1.0;
      utter.onstart = () => setAiSpeaking(true);
      utter.onend = () => setAiSpeaking(false);
      utter.onerror = () => setAiSpeaking(false);
      window.speechSynthesis.speak(utter);
    },
    [voiceOutputOn]
  );

  const interruptAI = useCallback(() => {
    if (typeof window !== "undefined" && "speechSynthesis" in window) {
      window.speechSynthesis.cancel();
    }
    setAiSpeaking(false);
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: "interrupt" }));
    }
  }, []);

  const sendCandidateTurn = useCallback(
    async (text: string) => {
      if (!sessionId || !text.trim()) return;
      const cleaned = text.trim();
      setTurns((prev) => [...prev, { speaker: "candidate", content: cleaned }]);
      setLoading(true);
      try {
        const res = await apiFetch<{
          difficulty: string;
          next_question: string;
        }>("interviews", `/v1/interviews/${sessionId}/answer`, {
          method: "POST",
          body: JSON.stringify({ answer: cleaned }),
        });
        setDifficulty(res.difficulty);
        setTurns((prev) => [
          ...prev,
          { speaker: "interviewer", content: res.next_question, difficulty: res.difficulty },
        ]);
        speakText(res.next_question);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to submit answer");
      } finally {
        setLoading(false);
      }
    },
    [sessionId, speakText]
  );

  function toggleMicrophone() {
    if (micOn) {
      recognitionRef.current?.stop();
      setMicOn(false);
      setPartialTranscript("");
      return;
    }

    const win = window as unknown as {
      SpeechRecognition?: new () => SpeechRecognitionLike;
      webkitSpeechRecognition?: new () => SpeechRecognitionLike;
    };
    const RecCtor = win.SpeechRecognition || win.webkitSpeechRecognition;
    if (!RecCtor) {
      setError("Browser SpeechRecognition is not supported here. Use Chrome/Edge or text input.");
      return;
    }

    interruptAI();
    const rec = new RecCtor();
    rec.continuous = true;
    rec.interimResults = true;
    rec.lang = "en-US";
    rec.onresult = (ev: SpeechRecognitionEventLike) => {
      let interim = "";
      let finalChunk = "";
      for (let i = ev.resultIndex; i < ev.results.length; i++) {
        const chunk = ev.results[i][0].transcript;
        if (ev.results[i].isFinal) {
          finalChunk += chunk + " ";
        } else {
          interim += chunk;
        }
      }
      if (interim) {
        interruptAI();
        setPartialTranscript(interim);
        if (wsRef.current?.readyState === WebSocket.OPEN) {
          wsRef.current.send(JSON.stringify({ type: "transcript_partial", text: interim }));
        }
      }
      if (finalChunk.trim()) {
        setPartialTranscript("");
        void sendCandidateTurn(finalChunk);
      }
    };
    rec.onerror = (ev) => {
      if (ev.error !== "aborted") {
        setError(`Microphone error: ${ev.error}`);
      }
      setMicOn(false);
    };
    rec.onend = () => {
      setMicOn(false);
    };

    recognitionRef.current = rec;
    rec.start();
    setMicOn(true);
    setError(null);
  }

  async function startSession() {
    setError(null);
    setLoading(true);
    try {
      const res = await apiFetch<{
        session: { id: string; current_difficulty: string; status: string };
        opening_question: string;
      }>("interviews", "/v1/interviews", {
        method: "POST",
        body: JSON.stringify({
          job_role: jobRole,
          interview_type: interviewType,
          personality,
        }),
      });
      setSessionId(res.session.id);
      setDifficulty(res.session.current_difficulty);
      setStatus(res.session.status);
      setTurns([
        {
          speaker: "interviewer",
          content: res.opening_question,
          difficulty: res.session.current_difficulty,
        },
      ]);
      speakText(res.opening_question);

      const token = getToken();
      if (token) {
        const wsBase = process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8016";
        const ws = new WebSocket(`${wsBase}/ws/interview/${res.session.id}?token=${token}`);
        wsRef.current = ws;
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to start interview");
    } finally {
      setLoading(false);
    }
  }

  async function handleTextSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!answer.trim()) return;
    const text = answer;
    setAnswer("");
    await sendCandidateTurn(text);
  }

  async function togglePause() {
    if (!sessionId) return;
    const action = status === "paused" ? "resume" : "pause";
    const res = await apiFetch<{ status: string }>(
      "interviews",
      `/v1/interviews/${sessionId}/${action}`,
      { method: "POST" }
    );
    setStatus(res.status);
    if (res.status === "paused") {
      interruptAI();
      recognitionRef.current?.stop();
    }
  }

  async function endSession() {
    if (!sessionId) return;
    interruptAI();
    recognitionRef.current?.stop();
    const res = await apiFetch<{ status: string }>(
      "interviews",
      `/v1/interviews/${sessionId}/end`,
      { method: "POST" }
    );
    setStatus(res.status);
  }

  return (
    <div className="min-h-screen bg-zinc-950">
      <Navbar />
      <main className="mx-auto max-w-4xl space-y-6 px-4 py-8">
        <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-zinc-800 bg-zinc-900/70 p-4">
          <div className="flex items-center gap-3">
            <div
              className={`flex h-10 w-10 items-center justify-center rounded-full ${
                aiSpeaking ? "animate-pulse bg-emerald-500/20 text-emerald-300" : "bg-indigo-500/20 text-indigo-300"
              }`}
            >
              <Bot className="h-5 w-5" />
            </div>
            <div>
              <div className="text-sm font-semibold text-white">
                AI Interviewer {aiSpeaking ? "· Speaking..." : micOn ? "· Listening..." : ""}
              </div>
              <div className="text-xs text-zinc-400">
                Status: <span className="text-zinc-200">{status}</span> · Difficulty:{" "}
                <span className="text-indigo-300">{difficulty}</span>
              </div>
            </div>
          </div>

          {sessionId && (
            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                onClick={() => {
                  if (voiceOutputOn) interruptAI();
                  setVoiceOutputOn((v) => !v);
                }}
                className="flex items-center gap-1.5 rounded-lg border border-zinc-700 px-3 py-1.5 text-xs text-zinc-200 hover:bg-zinc-800"
              >
                {voiceOutputOn ? <Volume2 className="h-3.5 w-3.5 text-indigo-400" /> : <VolumeX className="h-3.5 w-3.5" />}
                {voiceOutputOn ? "AI Voice On" : "AI Voice Off"}
              </button>
              <button
                type="button"
                onClick={toggleMicrophone}
                className={`flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs ${
                  micOn
                    ? "border-emerald-500/40 bg-emerald-500/15 text-emerald-300"
                    : "border-zinc-700 text-zinc-300 hover:bg-zinc-800"
                }`}
              >
                {micOn ? <Mic className="h-3.5 w-3.5" /> : <MicOff className="h-3.5 w-3.5" />}
                {micOn ? "Mic Live (Speak)" : "Enable Voice Mic"}
              </button>
              <button
                type="button"
                onClick={togglePause}
                className="flex items-center gap-1 rounded-lg border border-zinc-700 px-3 py-1.5 text-xs text-zinc-200 hover:bg-zinc-800"
              >
                {status === "paused" ? <Play className="h-3.5 w-3.5" /> : <Pause className="h-3.5 w-3.5" />}
                {status === "paused" ? "Resume" : "Pause"}
              </button>
              <button
                type="button"
                onClick={endSession}
                className="flex items-center gap-1 rounded-lg bg-red-600/80 px-3 py-1.5 text-xs text-white hover:bg-red-600"
              >
                <Square className="h-3.5 w-3.5" />
                End
              </button>
            </div>
          )}
        </div>

        {!sessionId ? (
          <div className="rounded-xl border border-zinc-800 bg-zinc-900/60 p-6 space-y-4">
            <h2 className="text-lg font-semibold text-white">Configure Voice / Text Interview</h2>
            <div className="grid gap-4 sm:grid-cols-3">
              <div>
                <label className="mb-1 block text-xs text-zinc-400">Target Role</label>
                <input
                  value={jobRole}
                  onChange={(e) => setJobRole(e.target.value)}
                  className="w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-sm text-white"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs text-zinc-400">Interview Type</label>
                <select
                  value={interviewType}
                  onChange={(e) => setInterviewType(e.target.value)}
                  className="w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-sm text-white"
                >
                  <option value="technical">Technical</option>
                  <option value="system_design">System Design</option>
                  <option value="project_deep_dive">Project Deep Dive</option>
                  <option value="coding">Coding / DSA</option>
                  <option value="behavioral">Behavioral</option>
                </select>
              </div>
              <div>
                <label className="mb-1 block text-xs text-zinc-400">Interviewer Style</label>
                <select
                  value={personality}
                  onChange={(e) => setPersonality(e.target.value)}
                  className="w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-sm text-white"
                >
                  <option value="balanced">Balanced & Professional</option>
                  <option value="friendly">Friendly & Conversational</option>
                  <option value="deep_technical">Deep Technical</option>
                  <option value="strict_respectful">Strict & Respectful</option>
                  <option value="senior_engineer">Senior Engineer</option>
                </select>
              </div>
            </div>
            <button
              onClick={startSession}
              disabled={loading}
              className="rounded-lg bg-indigo-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
            >
              {loading ? "Preparing Interview..." : "Begin Interview"}
            </button>
          </div>
        ) : (
          <div className="space-y-4">
            <div className="max-h-[55vh] space-y-3 overflow-y-auto rounded-xl border border-zinc-800 bg-zinc-900/40 p-4">
              {turns.map((t, i) => (
                <div
                  key={i}
                  className={`flex flex-col ${t.speaker === "candidate" ? "items-end" : "items-start"}`}
                >
                  <span className="mb-1 text-[11px] uppercase tracking-wide text-zinc-500">
                    {t.speaker === "interviewer" ? `AI Interviewer (${t.difficulty || difficulty})` : "You"}
                  </span>
                  <div
                    className={`max-w-[85%] rounded-xl px-4 py-2.5 text-sm ${
                      t.speaker === "candidate"
                        ? "bg-indigo-600 text-white"
                        : "border border-zinc-800 bg-zinc-900 text-zinc-100"
                    }`}
                  >
                    {t.content}
                  </div>
                </div>
              ))}
              {partialTranscript && (
                <div className="flex flex-col items-end opacity-75">
                  <span className="mb-1 text-[11px] uppercase tracking-wide text-emerald-400">
                    Live Speech...
                  </span>
                  <div className="max-w-[85%] rounded-xl border border-emerald-500/30 bg-emerald-950/40 px-4 py-2 text-sm text-emerald-200">
                    {partialTranscript}
                  </div>
                </div>
              )}
            </div>

            {status === "in_progress" && (
              <form onSubmit={handleTextSubmit} className="flex gap-2">
                <input
                  value={answer}
                  onChange={(e) => setAnswer(e.target.value)}
                  placeholder={micOn ? "Speaking via mic (or type here)..." : "Type your answer or click Enable Voice Mic..."}
                  className="flex-1 rounded-lg border border-zinc-800 bg-zinc-900 px-4 py-2.5 text-sm text-white focus:border-indigo-500 focus:outline-none"
                />
                <button
                  type="submit"
                  disabled={loading}
                  className="flex items-center gap-1.5 rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
                >
                  <Send className="h-4 w-4" />
                  Send
                </button>
              </form>
            )}
          </div>
        )}

        {error && (
          <div className="rounded-lg border border-red-500/30 bg-red-500/10 px-4 py-2 text-xs text-red-300">
            {error}
          </div>
        )}
      </main>
    </div>
  );
}
