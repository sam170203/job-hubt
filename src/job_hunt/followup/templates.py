"""Follow-up email templates — plain text, recruiter-optimized.

Each template returns (subject, body) as plain text strings.
Templates reference {placeholders} for per-application personalisation.
"""

from __future__ import annotations

from job_hunt.settings import sender_name


def followup_one(
    company: str,
    role: str,
    applied_date: str,
    contact_name: str | None = None,
) -> tuple[str, str]:
    """Day 7-10 follow-up — gentle check-in, highest reply rate (35-45%)."""
    greeting = f"Hi {contact_name}," if contact_name else "Hello,"
    subject = f"Following up on {company} — {role}"
    body = f"""\
{greeting}

I applied for the {role} position at {company} on {applied_date}
and wanted to check in. I'm particularly excited about the work
{company} is doing in this space.

Happy to provide any additional information that would be helpful in evaluating my application.

Best,
{sender_name()}
"""
    return subject, body


def followup_two(
    company: str,
    role: str,
    contact_name: str | None = None,
) -> tuple[str, str]:
    """Day 14-17 follow-up — circling back, lower reply rate (15-20%)."""
    greeting = f"Hi {contact_name}," if contact_name else "Hello,"
    subject = f"Re: {role} at {company}"
    body = f"""\
{greeting}

Just circling back on my application for the {role} role at {company}.
I wanted to reiterate my interest — my background in building
production systems aligns well with what the team is working on.

Is there any update on the timeline?

Thanks,
{sender_name()}
"""
    return subject, body


def scheduling_nudge(
    company: str,
    role: str,
    contact_name: str | None = None,
    dates: tuple[str, str, str] | None = None,
) -> tuple[str, str]:
    """Scheduling nudge — when interview is mentioned but no date is set (50-60% close rate)."""
    greeting = f"Hi {contact_name}," if contact_name else "Hello,"
    subject = f"Scheduling — {company} {role}"

    if dates:
        availability = f"""\
Here are my availability for this week:
- {dates[0]}
- {dates[1]}
- {dates[2]}

Any of these work for the team?"""
    else:
        availability = "Let me know what times work best for the team."

    body = f"""\
{greeting}

I'm excited to move forward! {availability}

Best,
{sender_name()}
"""
    return subject, body


def outreach_intro(
    company: str,
    role: str,
    contact_name: str | None = None,
) -> tuple[str, str]:
    """First contact about a role the user has not applied to yet."""
    greeting = f"Hi {contact_name}," if contact_name else "Hello,"
    subject = f"Reaching out — {role} at {company}"
    body = f"""\
{greeting}

I'm a software engineer with hands-on experience building production
systems, and I've been following {company}'s work in this space.
I noticed the {role} role and would love to introduce myself.

Is now a good time for a brief chat?

Best,
{sender_name()}
"""
    return subject, body
