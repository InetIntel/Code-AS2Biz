"""Versioned primary/other business response contract."""

CONTRACT = "business-tiers-v1"
NOTE_LIMIT = 240
INSTRUCTIONS = """
First identify every current, directly evidenced operation eligible under the
taxonomy. Then choose up to two categories that best describe the organization's
core operations. Use its stated mission, principal offerings, segment disclosures,
or other direct evidence of centrality. Repetition on a website is weak evidence.
Select a second primary category only when evidence independently establishes
that operation as core. One primary is sufficient when only one meets that bar.
A licence, registry entry, or menu item alone does not establish prominence,
and authorization alone does not establish that the service is actually offered.
For diversified groups, independently documented core segments can both qualify.
Put all other evidenced categories in other_business. Use each category once.
If no category can confidently be ranked as primary, leave primary_business
empty, retain the evidenced categories in other_business, and explain briefly
in note. Use note for exceptional cases (for example, several equally central
operations or a poor taxonomy fit), at most 240 characters. Use null for a
straightforward split, even when the organization has many business lines.
Do not use note to summarize evidence or restate the selected categories.
Do not invent a category or promote a weakly supported operation to fill a slot.
If no business can be classified, return both arrays empty and set the status
field to true. If any category is present, set the status field to false.
Return only the JSON object described by the schema.
"""


def schema(categories, status):
    array = {"type": "array", "items": {"type": "string", "enum": list(categories)}}
    properties = {
        "primary_business": array,
        "other_business": array,
        "note": {"type": ["string", "null"]},
        status: {"type": "boolean"},
    }
    return {"type": "object", "properties": properties,
            "required": list(properties), "additionalProperties": False}


def parse(payload, categories, status):
    if not isinstance(payload, dict) or set(payload) != {
        "primary_business", "other_business", "note", status,
    }:
        raise ValueError("unexpected business classification fields")
    primary, other, note = (payload[key] for key in
                            ("primary_business", "other_business", "note"))
    if not isinstance(primary, list) or not isinstance(other, list) or len(primary) > 2:
        raise ValueError("expected two category arrays and at most two primary categories")
    labels = primary + other
    if any(not isinstance(label, str) or label not in categories for label in labels):
        raise ValueError("unknown business category")
    if len(labels) != len(set(labels)):
        raise ValueError("business categories must be unique across both tiers")
    if note is not None and (not isinstance(note, str) or not note.strip() or len(note) > NOTE_LIMIT):
        raise ValueError("expected a short note or null")
    if other and not primary and note is None:
        raise ValueError("a note is required when evidenced categories cannot be ranked")
    if type(payload[status]) is not bool or payload[status] != (not labels):
        raise ValueError("classification status and categories disagree")
    return payload
