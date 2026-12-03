"""Smart Help Center: a reliable, fully offline question-and-answer system
over a fixed topic list, using keyword matching - not a large language
model, and never described as one."""

from dataclasses import dataclass


@dataclass(frozen=True)
class HelpTopic:
    topic_id: str
    question: str
    answer: str
    roles: tuple[str, ...]
    keywords: tuple[str, ...]


TOPICS: tuple[HelpTopic, ...] = (
    HelpTopic(
        "apply",
        "How do I apply for an opportunity?",
        "Open Explore Opportunities, find one you like, and click Apply. Track its status anytime under My Applications.",
        ("volunteer",),
        ("apply", "application", "opportunity", "sign up"),
    ),
    HelpTopic(
        "withdraw",
        "How do I withdraw an application?",
        "Open My Applications or Explore Opportunities and click Withdraw next to a pending, approved, or waitlisted application.",
        ("volunteer",),
        ("withdraw", "cancel", "application", "leave"),
    ),
    HelpTopic(
        "match_score",
        "How are recommendation scores calculated?",
        "ImpactMatch combines your preferred categories (35%), matching skills (25%), matching interests (20%), "
        "availability (10%), and location (10%) into one explainable score out of 100. Click \"Why This Match?\" "
        "on any recommendation to see exactly which factors applied to you.",
        ("volunteer",),
        ("recommend", "match", "score", "impactmatch", "percentage", "why"),
    ),
    HelpTopic(
        "hours",
        "How do I see my volunteer hours?",
        "Open Volunteer Hours to see your verified hours, hours pending an organization's verification, and a full history by event.",
        ("volunteer",),
        ("hours", "verified", "pending", "history"),
    ),
    HelpTopic(
        "create_event",
        "How do I create a new opportunity?",
        "Open Opportunities and click + New Opportunity. Fill out the form and click Publish once you want volunteers to see it.",
        ("org_admin",),
        ("create", "new", "opportunity", "event", "publish"),
    ),
    HelpTopic(
        "verify_hours",
        "How do I verify volunteer hours?",
        "Open Attendance, mark the volunteer Present for their event, then click the Verify button that appears. "
        "Verifying locks the record in, and it then counts toward the volunteer's verified total.",
        ("org_admin",),
        ("verify", "hours", "attendance", "present", "mark"),
    ),
    HelpTopic(
        "staffing",
        "How does Community Pulse decide what's high priority?",
        "Each published, upcoming opportunity gets a 0-100 priority score from how many spots are still open "
        "(60% of the score) and how soon it starts (40%, maxed out inside 14 days). A higher score means recruit for it first.",
        ("org_admin",),
        ("staffing", "priority", "community pulse", "understaffed", "recruit"),
    ),
    HelpTopic(
        "insights",
        "What do the Volunteer Insights numbers mean?",
        "Repeat Participation Rate is the share of your approved volunteers who've been approved more than once. "
        "Attendance Rate is how often a marked volunteer actually showed up. Both show \"not enough data\" instead "
        "of a misleading 0% until there's enough history to compute them.",
        ("org_admin",),
        ("insights", "repeat", "attendance rate", "statistics"),
    ),
    HelpTopic(
        "waitlist",
        "How does the waitlist work?",
        "If an opportunity is full, an organization can waitlist a pending application instead of rejecting it. "
        "If an approved volunteer later withdraws, the longest-waiting waitlisted volunteer is automatically approved.",
        ("volunteer", "org_admin"),
        ("waitlist", "full", "capacity", "promote"),
    ),
    HelpTopic(
        "theme",
        "How do I switch between light and dark mode?",
        "Click the sun/moon icon near the bottom of the sidebar. Your choice is remembered next time you open ServeSync.",
        ("volunteer", "org_admin"),
        ("theme", "dark mode", "light mode", "appearance", "color"),
    ),
)


class HelpCenterService:
    def topics_for_role(self, role: str) -> list[HelpTopic]:
        return [t for t in TOPICS if role in t.roles]

    def search(self, query: str, role: str) -> list[HelpTopic]:
        candidates = self.topics_for_role(role)
        query = query.strip().lower()
        if not query:
            return candidates

        query_words = query.split()
        scored = []
        for topic in candidates:
            # Keyword hits are weighted double a plain question-word match,
            # since a topic's keywords were hand-picked to mean "this is
            # really about that topic" rather than incidental word overlap.
            score = 0
            score += sum(2 for kw in topic.keywords if kw in query)
            score += sum(1 for word in query_words if word in topic.question.lower())
            if query in topic.question.lower() or query in topic.answer.lower():
                score += 1
            if score > 0:
                scored.append((score, topic))

        scored.sort(key=lambda pair: pair[0], reverse=True)
        return [topic for _, topic in scored]
