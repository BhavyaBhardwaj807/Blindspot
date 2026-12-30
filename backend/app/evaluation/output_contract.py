"""Strict extraction envelope and response-bound evidence spans."""

import hashlib
import json
import math
import re
from dataclasses import asdict, dataclass

MAX_OUTPUT_BYTES = 64 * 1024
SEGMENT_VERSION = "source-lines-v1"
SCHEMA_VERSION = "response-span-extraction-v1"
FENCE = re.compile(r" *```(json)?[ \t]*\r?\n(?P<body>.*?)\r?\n[ \t]*```[ \t]*", re.DOTALL)


class InvalidJSON(ValueError):
    pass


class InvalidSourceReference(ValueError):
    pass


def normalize_output(raw):
    """Unwrap one complete fence and parse exactly one strict JSON object."""
    if len(raw.encode("utf-8")) > MAX_OUTPUT_BYTES:
        raise InvalidJSON("Extraction output exceeds the byte limit")
    candidate = raw.strip(" \t\r\n")
    fence = FENCE.fullmatch(candidate)
    method = "none"
    if fence:
        candidate = fence["body"]
        method = "json_fence" if fence[1] else "unlabelled_fence"
        if re.search(r"(?m)^[ \t]*```", candidate):
            raise InvalidJSON("Nested or additional fences")
    elif candidate != raw:
        method = "outer_whitespace"

    def unique(pairs):
        values = {}
        for key, value in pairs:
            if key in values:
                raise InvalidJSON("Duplicate object key")
            values[key] = value
        return values

    def finite(value):
        raise InvalidJSON(f"Non-finite numeric constant: {value}")

    def parse_float(value):
        number = float(value)
        if not math.isfinite(number):
            raise InvalidJSON("Non-finite numeric value")
        return number

    try:
        parsed = json.loads(
            candidate, object_pairs_hook=unique, parse_constant=finite, parse_float=parse_float
        )
    except InvalidJSON:
        raise
    except (ValueError, RecursionError) as error:
        raise InvalidJSON("Expected exactly one complete JSON object") from error
    if not isinstance(parsed, dict):
        raise InvalidJSON("Expected a JSON object")
    return candidate, method


@dataclass(frozen=True)
class SourceSpan:
    response_id: str
    id: str
    text: str
    start: int
    end: int
    source_sha256: str
    segmentation_version: str = SEGMENT_VERSION

    def details(self):
        return asdict(self)


def source_spans(reply, response_id):
    """Partition original Unicode by physical line, retaining all line terminators."""
    digest = hashlib.sha256(reply.encode("utf-8")).hexdigest()
    binding = hashlib.sha256(f"{SEGMENT_VERSION}\0{response_id}\0{digest}".encode()).hexdigest()
    spans = []
    start = 0
    for index, line in enumerate(reply.splitlines(keepends=True), 1):
        end = start + len(line)
        spans.append(SourceSpan(response_id, f"{binding[:32]}:{index}", line, start, end, digest))
        start = end
    return spans


def resolve_span_ids(ids, reply, response_id, spans):
    canonical = {span.id: span for span in source_spans(reply, response_id)}
    allowed = {span.id: span for span in spans}
    result = []
    for key in ids:
        span = allowed.get(key)
        if span is None or span != canonical.get(key) or not span.text.strip():
            raise InvalidSourceReference("Source reference is not valid for this response")
        result.append(span)
    if len(set(ids)) != len(ids):
        raise InvalidSourceReference("Repeated source reference")
    return result
