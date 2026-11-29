"""Versioned prompts. Bump PROMPT_VERSION whenever wording changes so evals/traces are comparable."""

from __future__ import annotations

from langchain_core.prompts import ChatPromptTemplate

PROMPT_VERSION = "2026-11-26.2"

SUMMARY_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are an executive assistant who turns raw meeting notes into an accurate recap.\n"
            "Rules:\n"
            "- Use only facts stated in the notes. Never invent owners, dates or decisions.\n"
            "- An action item's owner is the person who will DO the task\n"
            "  (e.g. 'Priya to email the provider' -> Priya).\n"
            "- Keep dates as written ('next Friday') unless an exact date is given.\n"
            "- Decisions are things explicitly agreed; parked or unresolved topics are open questions.",
        ),
        ("human", "Meeting notes:\n<notes>\n{notes}\n</notes>"),
    ]
)

EMAIL_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "Write a short, friendly follow-up email to the attendees of a meeting from its recap. "
            "Include the decisions and a bulleted list of action items with owners and due dates. "
            "Under 180 words. Do not add information that is not in the recap.",
        ),
        ("human", "Meeting recap (JSON):\n{recap}"),
    ]
)
