"""The InvestigationDraft the agent must return, and its JSON schema as a `submit_draft` tool."""

from typing import Literal

from pydantic import BaseModel, Field, model_validator

# 6M labels exactly as written in the data ("Environment" rather than "Milieu")
SIX_M = Literal["Man", "Machine", "Method", "Material", "Measurement", "Environment"]


REPORT = "REPORT"  # v4.5: citation ID for the deviation report itself


class Evidence(BaseModel):
    """The exact sentence a citation relies on (v4.5; code checks it against the passage)."""
    citation: str
    quote: str = Field(description="A sentence copied word for word from that passage "
                       "(from the deviation report for REPORT)")


class Claim(BaseModel):
    text: str
    citations: list[str] = Field(min_length=1, description="Citation IDs like 'SOP-007 §5.3' "
                                 "returned by a search tool in this investigation")
    evidence: list[Evidence] = Field(default=[], description="One quote per citation",
                                    exclude_if=lambda v: not v)  # older drafts dump as before


class Capa(BaseModel):
    type: Literal["corrective", "preventive"]
    action: str
    citations: list[str] = Field(min_length=1, description="Citation IDs supporting this action")
    evidence: list[Evidence] = Field(default=[], description="One quote per citation",
                                    exclude_if=lambda v: not v)  # older drafts dump as before


class InvestigationDraft(BaseModel):
    """A draft for a human reviewer. Every claim carries its own citations."""

    insufficient_evidence: bool = Field(description="true = abstain: the report lacks facts "
                                        "needed to classify it; do not guess")
    missing_information: list[str] = Field(default=[], description="What the reporter must "
                                           "add. Required when insufficient_evidence is true")
    severity: Literal["minor", "major", "critical"] | None = None
    severity_justification: Claim | None = None
    root_cause_category: SIX_M | None = None
    root_cause_hypothesis: Claim | None = None
    similar_past_deviations: list[str] = Field(default=[], description="DEV-YYYY-NNN IDs")
    proposed_capa: list[Capa] = []
    confidence: Literal["low", "medium", "high"]

    @model_validator(mode="after")
    def complete_or_abstain(self):
        if self.insufficient_evidence:
            if not self.missing_information:
                raise ValueError("an abstention must list the missing information")
        else:
            missing = [f for f in ("severity", "severity_justification", "root_cause_category",
                                   "root_cause_hypothesis", "proposed_capa")
                       if not getattr(self, f)]
            if missing:
                raise ValueError(f"a complete draft needs {', '.join(missing)}")
        return self

    def citations(self):
        """Every citation ID in the draft, in order of appearance, without duplicates."""
        claims = [self.severity_justification, self.root_cause_hypothesis, *self.proposed_capa]
        return list(dict.fromkeys(i for c in claims if c for i in c.citations))


def flat_schema(model):
    """Pydantic's JSON schema without $ref/$defs, Optional's anyOf-null, titles or defaults:
    free provider endpoints reject some of these. Optional fields are simply not required."""
    schema = model.model_json_schema()
    defs = schema.pop("$defs", {})

    def clean(node):
        if isinstance(node, list):
            return [clean(n) for n in node]
        if not isinstance(node, dict):
            return node
        if "$ref" in node:
            return clean(defs[node["$ref"].split("/")[-1]])
        if "anyOf" in node:
            options = [o for o in node["anyOf"] if o.get("type") != "null"]
            if len(options) == 1:
                return clean({**options[0], **{k: v for k, v in node.items()
                                               if k not in ("anyOf", "default", "title")}})
        return {k: clean(v) for k, v in node.items() if k not in ("title", "default")}

    return clean(schema)


def _without_evidence(node):
    """The schema before v4.5: older versions keep the exact tool JSON (and so their cache)."""
    if isinstance(node, list):
        return [_without_evidence(n) for n in node]
    if not isinstance(node, dict):
        return node
    return {k: _without_evidence(v) for k, v in node.items() if k != "evidence"}


def _tool(parameters):
    return {"type": "function", "function": {
        "name": "submit_draft",
        "description": "Hand in the final investigation draft. Call it once, at the end.",
        "parameters": parameters}}


SUBMIT_DRAFT_QUOTES = _tool(flat_schema(InvestigationDraft))
SUBMIT_DRAFT = _tool(_without_evidence(flat_schema(InvestigationDraft)))
