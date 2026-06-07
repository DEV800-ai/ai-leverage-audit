"use client";

import { useState, useEffect, Suspense } from "react";
import { useSearchParams } from "next/navigation";
import Link from "next/link";
import { Loader2, CheckCircle2 } from "lucide-react";
import { submitBetaFeedback } from "@/lib/api";

const inputCls =
  "w-full border border-gray-200 rounded-lg px-3 py-2 text-sm text-gray-900 " +
  "focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent " +
  "placeholder:text-gray-300";

const textareaCls = inputCls + " resize-none";

function RatingInput({
  value,
  onChange,
}: {
  value: number;
  onChange: (v: number) => void;
}) {
  return (
    <div className="flex gap-2 mt-1">
      {[1, 2, 3, 4, 5].map((n) => (
        <button
          key={n}
          type="button"
          onClick={() => onChange(n)}
          className={`w-9 h-9 rounded-lg border text-sm font-medium transition-colors
            ${value === n
              ? "bg-indigo-600 border-indigo-600 text-white"
              : "border-gray-200 text-gray-500 hover:border-indigo-400 hover:text-indigo-600"
            }`}
        >
          {n}
        </button>
      ))}
    </div>
  );
}

function FeedbackPageInner() {
  // useParams() returns the build-time placeholder with output:'export' — read from URL directly
  const [session_id, setSessionId] = useState('');
  const searchParams = useSearchParams();

  useEffect(() => {
    setSessionId(decodeURIComponent(window.location.pathname.split('/').filter(Boolean)[1] || ''));
  }, []);
  const token = searchParams.get("token") ?? "";
  const runId = searchParams.get("run") ?? session_id;

  const [submitted, setSubmitted] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [clarityScore, setClarityScore] = useState(0);
  const [relevanceScore, setRelevanceScore] = useState(0);
  const [tooGeneric, setTooGeneric] = useState<"yes" | "no" | "">( "");
  const [wouldTryBet, setWouldTryBet] = useState("");
  const [willingnessToPay, setWillingnessToPay] = useState("");
  const [mostUsefulPart, setMostUsefulPart] = useState("");
  const [mostConfusingPart, setMostConfusingPart] = useState("");
  const [missingOrWrong, setMissingOrWrong] = useState("");
  const [permissionToContact, setPermissionToContact] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      await submitBetaFeedback({
        session_id,
        token,
        clarity_score: clarityScore,
        relevance_score: relevanceScore,
        too_generic: tooGeneric === "yes" ? 1 : 0,
        would_try_bet: wouldTryBet,
        willingness_to_pay: willingnessToPay,
        most_useful_part: mostUsefulPart,
        most_confusing_part: mostConfusingPart,
        missing_or_wrong: missingOrWrong,
        permission_to_contact: permissionToContact,
      });
      setSubmitted(true);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong");
    } finally {
      setSubmitting(false);
    }
  }

  if (submitted) {
    return (
      <main className="min-h-screen bg-gray-50 flex items-center justify-center px-6">
        <div className="max-w-md w-full text-center">
          <CheckCircle2 className="w-12 h-12 text-emerald-500 mx-auto mb-4" />
          <h1 className="text-xl font-semibold text-gray-900 mb-2">
            Thank you — your feedback shapes the next version.
          </h1>
          {permissionToContact && (
            <p className="text-gray-500 text-sm mb-6">
              If you agreed to be contacted, I may reach out for a short follow-up conversation.
            </p>
          )}
          <Link
            href={`/report/${runId}${token ? `?token=${encodeURIComponent(token)}&session=${encodeURIComponent(session_id)}` : ""}`}
            className="text-sm text-indigo-600 hover:underline"
          >
            View your audit →
          </Link>
        </div>
      </main>
    );
  }

  return (
    <main className="min-h-screen bg-gray-50">
      {/* Header */}
      <div className="border-b border-gray-100 bg-white px-6 py-4">
        <div className="max-w-2xl mx-auto">
          <span className="font-semibold text-gray-900 text-sm">AI Leverage Audit — Feedback</span>
        </div>
      </div>

      <div className="max-w-2xl mx-auto px-6 py-10">
        <h1 className="text-2xl font-bold text-gray-900 mb-2">How did the audit go?</h1>
        <p className="text-sm text-gray-400 mb-8">
          Your honest feedback shapes the next version. Takes about 2 minutes.
        </p>

        <form onSubmit={handleSubmit} className="flex flex-col gap-8">
          {/* 1. Clarity */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              1. Was the 30-day recommendation clear?
            </label>
            <p className="text-xs text-gray-400 mb-1">1 = not at all, 5 = very clear</p>
            <RatingInput value={clarityScore} onChange={setClarityScore} />
          </div>

          {/* 2. Relevance */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              2. Did the recommendation feel relevant to your business?
            </label>
            <p className="text-xs text-gray-400 mb-1">1 = not relevant, 5 = very relevant</p>
            <RatingInput value={relevanceScore} onChange={setRelevanceScore} />
          </div>

          {/* 3. Too generic */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              3. Did anything feel too generic or not specific to your situation?
            </label>
            <div className="flex gap-3">
              {(["yes", "no"] as const).map((opt) => (
                <button
                  key={opt}
                  type="button"
                  onClick={() => setTooGeneric(opt)}
                  className={`px-5 py-2 rounded-lg border text-sm font-medium transition-colors capitalize
                    ${tooGeneric === opt
                      ? "bg-indigo-600 border-indigo-600 text-white"
                      : "border-gray-200 text-gray-500 hover:border-indigo-400 hover:text-indigo-600"
                    }`}
                >
                  {opt === "yes" ? "Yes" : "No"}
                </button>
              ))}
            </div>
          </div>

          {/* 4. Would try bet */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              4. Would you actually try this 30-day experiment?
            </label>
            <div className="flex gap-3">
              {["Yes", "No", "Maybe"].map((opt) => (
                <button
                  key={opt}
                  type="button"
                  onClick={() => setWouldTryBet(opt)}
                  className={`px-5 py-2 rounded-lg border text-sm font-medium transition-colors
                    ${wouldTryBet === opt
                      ? "bg-indigo-600 border-indigo-600 text-white"
                      : "border-gray-200 text-gray-500 hover:border-indigo-400 hover:text-indigo-600"
                    }`}
                >
                  {opt}
                </button>
              ))}
            </div>
          </div>

          {/* 5. Most useful */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              5. What was the most useful part of the audit?
            </label>
            <textarea
              rows={3}
              className={textareaCls}
              value={mostUsefulPart}
              onChange={(e) => setMostUsefulPart(e.target.value)}
              placeholder="The specific metrics for success and failure were really helpful..."
            />
          </div>

          {/* 6. Confusing / missing */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              6. What was confusing or missing?
            </label>
            <textarea
              rows={3}
              className={textareaCls}
              value={mostConfusingPart}
              onChange={(e) => setMostConfusingPart(e.target.value)}
              placeholder="I wasn't sure how to measure..."
            />
          </div>

          {/* 7. Willingness to pay */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              7. If this helped you save time or avoid a mistake, what would you expect to pay for it?
            </label>
            <input
              type="text"
              className={inputCls}
              value={willingnessToPay}
              onChange={(e) => setWillingnessToPay(e.target.value)}
              placeholder="e.g. $50 one-time, $20/month, nothing..."
            />
          </div>

          {/* 8. Permission */}
          <div>
            <label className="flex items-start gap-3 cursor-pointer">
              <input
                type="checkbox"
                checked={permissionToContact}
                onChange={(e) => setPermissionToContact(e.target.checked)}
                className="mt-0.5 w-4 h-4 rounded border-gray-300 text-indigo-600
                  focus:ring-indigo-500"
              />
              <span className="text-sm text-gray-700">
                8. Can I contact you for a short follow-up conversation? (15 min, optional)
              </span>
            </label>
          </div>

          {error && (
            <div className="p-4 bg-red-50 border border-red-200 rounded-lg text-sm text-red-700">
              {error}
            </div>
          )}

          <div className="flex items-center justify-between">
            <button
              type="submit"
              disabled={submitting}
              className="flex items-center gap-2 bg-indigo-600 text-white px-6 py-2.5
                rounded-lg font-medium text-sm hover:bg-indigo-700 transition-colors
                disabled:opacity-60 disabled:cursor-not-allowed"
            >
              {submitting ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" /> Submitting…
                </>
              ) : (
                "Submit feedback"
              )}
            </button>
          </div>
        </form>
      </div>
    </main>
  );
}

export default function FeedbackPage() {
  return (
    <Suspense fallback={
      <main className="min-h-screen bg-gray-50 flex items-center justify-center">
        <Loader2 className="w-8 h-8 text-indigo-500 animate-spin" />
      </main>
    }>
      <FeedbackPageInner />
    </Suspense>
  );
}
