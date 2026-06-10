"""Email templates for bet reminders."""

from __future__ import annotations


def bet_reminder_html(bet_title: str, day: int, workflow_run_id: str, base_url: str) -> str:
    report_url = f"{base_url}/report/{workflow_run_id}"
    return f"""
<!DOCTYPE html>
<html>
<body style="font-family:sans-serif;max-width:560px;margin:0 auto;padding:24px;color:#111">
  <h2 style="font-size:20px;margin-bottom:8px">Day {day} check-in: {bet_title}</h2>
  <p style="color:#555;margin-bottom:24px">
    You're {day} days into your 30-day AI bet. Time for a quick check-in.
  </p>
  <p style="margin-bottom:8px"><strong>This week, ask yourself:</strong></p>
  <ul style="color:#555;padding-left:20px;margin-bottom:24px">
    <li>Is the workflow saving the time you expected?</li>
    <li>What surprised you — good or bad?</li>
    <li>Do you need to adjust your approach for the next stretch?</li>
  </ul>
  <a href="{report_url}"
     style="display:inline-block;background:#4f46e5;color:#fff;padding:12px 24px;
            border-radius:8px;text-decoration:none;font-weight:500">
    View your audit &amp; playbook
  </a>
  <p style="margin-top:32px;font-size:12px;color:#999">
    AI Leverage Audit · <a href="{base_url}/settings" style="color:#999">manage notifications</a>
  </p>
</body>
</html>
"""


def bet_reminder_text(bet_title: str, day: int, workflow_run_id: str, base_url: str) -> str:
    return (
        f"Day {day} check-in: {bet_title}\n\n"
        f"You're {day} days into your 30-day AI bet.\n\n"
        f"This week, ask yourself:\n"
        f"- Is the workflow saving the time you expected?\n"
        f"- What surprised you — good or bad?\n"
        f"- Do you need to adjust for the next stretch?\n\n"
        f"View your audit: {base_url}/report/{workflow_run_id}\n\n"
        f"Manage notifications: {base_url}/settings"
    )
