"use client";

import { useEffect, useState, Suspense } from "react";
import Link from "next/link";
import { Loader2, CheckCircle2 } from "lucide-react";
import {
  validateBetaToken,
  getBetaSession,
  type BetaValidateResponse,
  type BetaSession,
} from "@/lib/api";

function BetaPageInner() {
  // useParams() returns the build-time placeholder with output:'export' — read from URL directly
  const [token, setToken] = useState('');
  const [loading, setLoading] = useState(true);
  const [validate, setValidate] = useState<BetaValidateResponse | null>(null);
  const [session, setSession] = useState<BetaSession | null>(null);

  useEffect(() => {
    const t = decodeURIComponent(window.location.pathname.split('/').filter(Boolean)[1] || '');
    setToken(t);
    if (!t) { setLoading(false); return; }
    validateBetaToken(t).then(async (v) => {
      setValidate(v);
      if (v.valid && (v.status === "completed" || v.status === "feedback_given")) {
        const s = await getBetaSession(t);
        setSession(s);
      }
      setLoading(false);
    });
  }, []);

  if (loading) {
    return (
      <main className="min-h-screen bg-gray-50 flex items-center justify-center">
        <Loader2 className="w-8 h-8 text-indigo-500 animate-spin" />
      </main>
    );
  }

  if (!validate?.valid) {
    return (
      <main className="min-h-screen bg-gray-50 flex items-center justify-center px-6">
        <div className="max-w-md text-center">
          <div className="w-12 h-12 bg-gray-100 rounded-full flex items-center justify-center mx-auto mb-4">
            <span className="text-2xl">🔒</span>
          </div>
          <h1 className="text-xl font-semibold text-gray-900 mb-2">Invite not found</h1>
          <p className="text-gray-500 text-sm">
            This beta invite is not valid. Please contact the project owner.
          </p>
        </div>
      </main>
    );
  }

  // Already completed — show resume view
  if (validate.status === "completed" || validate.status === "feedback_given") {
    const sessionId = session?.session_id ?? validate.session_id;
    const workflowRunId = session?.workflow_run_id;
    return (
      <main className="min-h-screen bg-gray-50 flex items-center justify-center px-6">
        <div className="max-w-md w-full text-center">
          <CheckCircle2 className="w-12 h-12 text-emerald-500 mx-auto mb-4" />
          <h1 className="text-xl font-semibold text-gray-900 mb-2">
            Welcome back{validate.name ? `, ${validate.name}` : ""}!
          </h1>
          <p className="text-gray-500 text-sm mb-6">Your audit is ready.</p>
          {workflowRunId && sessionId ? (
            <Link
              href={`/report/${workflowRunId}?token=${encodeURIComponent(token)}&session=${encodeURIComponent(sessionId)}`}
              className="inline-flex items-center gap-2 bg-indigo-600 text-white px-6 py-2.5
                rounded-lg font-medium text-sm hover:bg-indigo-700 transition-colors"
            >
              View your audit →
            </Link>
          ) : (
            <p className="text-xs text-gray-400">Session details unavailable.</p>
          )}
        </div>
      </main>
    );
  }

  // Invited or started — show landing
  return (
    <main className="min-h-screen bg-gray-50">
      {/* Header */}
      <div className="border-b border-gray-100 bg-white px-6 py-4">
        <div className="max-w-2xl mx-auto">
          <span className="font-semibold text-gray-900 text-sm">AI Leverage Audit</span>
        </div>
      </div>

      <div className="max-w-2xl mx-auto px-6 py-12">
        {/* Badge */}
        <div className="inline-flex items-center gap-1.5 bg-indigo-50 border border-indigo-200
          text-indigo-700 text-xs font-semibold px-3 py-1 rounded-full mb-6">
          Private Beta
        </div>

        {validate.name && (
          <p className="text-sm text-indigo-600 font-medium mb-3">
            Hi {validate.name}, your invite is ready.
          </p>
        )}

        <h1 className="text-3xl font-bold text-gray-900 mb-4">
          Your free AI Leverage Audit
        </h1>

        <p className="text-gray-600 mb-8 leading-relaxed">
          I&apos;m testing a structured tool for solopreneurs and small business owners
          who want to use AI without guessing. The audit helps you find one workflow
          worth testing — and where AI should stay out.
        </p>

        {/* What you'll get */}
        <div className="bg-white border border-gray-200 rounded-xl px-6 py-5 mb-8">
          <h2 className="text-sm font-semibold text-gray-900 mb-4 uppercase tracking-wide">
            What you&apos;ll get
          </h2>
          <ul className="space-y-3">
            {[
              "A workflow map of your business",
              "One 30-day AI experiment — with a measurable success and failure metric",
              "Clear guidance on which areas should stay human",
              "A living playbook that evolves with each cycle",
            ].map((item) => (
              <li key={item} className="flex items-start gap-3 text-sm text-gray-700">
                <CheckCircle2 className="w-4 h-4 text-indigo-500 shrink-0 mt-0.5" />
                {item}
              </li>
            ))}
          </ul>
        </div>

        {/* Privacy note */}
        <p className="text-xs text-gray-400 mb-8">
          Your business details are used to generate your audit. They are not published or sold.
        </p>

        {/* CTA */}
        <Link
          href={`/intake?token=${encodeURIComponent(token)}`}
          className="inline-flex items-center gap-2 bg-indigo-600 text-white px-8 py-3
            rounded-lg font-semibold text-base hover:bg-indigo-700 transition-colors"
        >
          Start my beta audit →
        </Link>
      </div>
    </main>
  );
}

export default function BetaPage() {
  return (
    <Suspense fallback={
      <main className="min-h-screen bg-gray-50 flex items-center justify-center">
        <Loader2 className="w-8 h-8 text-indigo-500 animate-spin" />
      </main>
    }>
      <BetaPageInner />
    </Suspense>
  );
}
