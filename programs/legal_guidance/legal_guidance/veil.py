"""CRASH / VEIL legal activation and the advocacy letter draft, as their own program.

Copied word for word from InnerLight's live main program (innerlight_system.py
and axiom_harmony_unified_app.py), so it cannot drift. These are advocacy
drafts and research organization, never legal advice.
"""
from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from typing import Any, Dict


# ---- copied word for word from InnerLight main (axiom_harmony_unified_app.py) ----
def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def fingerprint(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:16]


def draft_legal_response(issue: str, jurisdiction: str, channel: str) -> Dict[str, Any]:
    clean_issue = issue.strip()
    clean_jurisdiction = jurisdiction.strip() or "Relevant Jurisdiction"
    clean_channel = channel.strip() or "Public Official"
    title = f"Draft Response Regarding {clean_issue[:80]}"
    today = datetime.now().strftime("%B %d, %Y")
    letter = (
        f"{today}\n\n"
        f"To: {clean_channel}\n"
        f"Jurisdiction: {clean_jurisdiction}\n\n"
        f"Re: Request for review and corrective action\n\n"
        f"We request review of the following issue: {clean_issue}\n\n"
        "This draft asks the recipient to preserve access, review the factual record, identify the legal authority for any restriction, "
        "and provide a written response explaining available appeal, accommodation, or reconsideration procedures.\n\n"
        "Requested action:\n"
        "1. Pause or review the challenged restriction.\n"
        "2. Preserve relevant records and communications.\n"
        "3. Identify affected groups and available accommodations.\n"
        "4. Provide a written explanation and timeline for resolution.\n\n"
        "CRASH/VEIL routing:\n"
        "1. Start legal research with Cornell Law Legal Information Institute.\n"
        "2. Check local/neighborhood, city, county, state, federal, agency/regulator, court, and legislative pathways.\n"
        "3. Prepare evidence, timeline, official-letter, legislative-proposal, petition, and attorney-review outputs as needed.\n\n"
        "This is a generated draft for review, not legal advice."
    )
    return {
        "title": title,
        "jurisdiction": clean_jurisdiction,
        "channel": clean_channel,
        "letter": letter,
        "notice": "Generated draft for review only; consult qualified counsel before filing or sending.",
    }


# ---- copied word for word from InnerLight main (innerlight_system.py) ----
class VEIL:
    """The legal activation part of InnerLight's routing core."""

    LEGAL_TERMS = [
        "medication", "pharmacy", "prescription", "insurance", "denied",
        "access", "daughter", "son", "child", "school", "iep", "504",
        "accommodation", "discrimination", "court", "law", "rights",
        "custody", "guardian", "hospital", "agency", "state", "federal",
        "city", "county", "police", "housing", "benefits",
    ]

    def _legal_activation(self, payload: Dict[str, Any], message: str, profile: Dict[str, str]) -> Dict[str, Any]:
        legal_issue = str(payload.get("legal_issue", "")).strip()
        text = f"{message} {legal_issue}".lower()
        activated = bool(legal_issue) or any(term in text for term in self.LEGAL_TERMS)
        issue = legal_issue or message
        special_tracks = []
        if any(term in text for term in ["medication", "pharmacy", "prescription"]):
            special_tracks.extend(["healthcare_access", "pharmacy_access", "medication_continuity"])
        if any(term in text for term in ["daughter", "son", "child", "school", "iep", "504"]):
            special_tracks.extend(["child_family_rights", "education_access"])
        if any(term in text for term in ["insurance", "benefits", "denied"]):
            special_tracks.append("insurance_or_benefits_review")

        return {
            "activated": activated,
            "engine": "CRASH Supreme Engine + VEIL Legislation Engine",
            "issue_fingerprint": self._fingerprint(issue) if issue else "",
            "research_start": "Cornell Law Legal Information Institute, then local/state/federal authority review",
            "jurisdiction_layers": [
                "local/neighborhood",
                "city",
                "county",
                "state",
                "federal",
                "agency/regulator",
                "court pathway",
                "legislative pathway",
            ],
            "special_tracks": sorted(set(special_tracks)),
            "outputs_to_prepare": [
                "issue profile",
                "jurisdiction map",
                "evidence and timeline questions",
                "agency/official letter draft",
                "legislative proposal draft",
                "petition/community escalation draft",
                "attorney-review litigation or injunction outline",
            ],
            "notice": "Legal outputs are advocacy drafts and research organization, not legal advice.",
        }

    @staticmethod
    def _fingerprint(value: str) -> str:
        return hashlib.sha256(value.encode("utf-8")).hexdigest()[:16]


    def legal_activation(self, payload: Dict[str, Any], message: str = "", profile: Dict[str, str] | None = None) -> Dict[str, Any]:
        """Same front door as the live site's InnerLightSystem.legal_activation.
        The profile is not used by the activation itself."""
        return self._legal_activation(payload, message or str(payload.get("legal_issue", "")), profile or {})
