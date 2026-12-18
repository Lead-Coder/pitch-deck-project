import json
import os

from openai import OpenAI

from app.schemas import Analysis, Finding


def _client_and_model() -> tuple[OpenAI, str]:
    groq_key = os.getenv("GROQ_API_KEY")
    configured_openai_key = os.getenv("OPENAI_API_KEY")
    # Accept a Groq key mistakenly stored under OPENAI_API_KEY; prefer GROQ_API_KEY.
    if not groq_key and configured_openai_key and configured_openai_key.startswith("gsk_"):
        groq_key = configured_openai_key
    if groq_key:
        model = os.getenv("GROQ_MODEL") or os.getenv("OPENAI_MODEL", "openai/gpt-oss-20b")
        if model == "gpt-oss-20b":
            model = "openai/gpt-oss-20b"
        return (
            OpenAI(api_key=groq_key, base_url="https://api.groq.com/openai/v1"),
            model,
        )
    openai_key = configured_openai_key
    if openai_key:
        return OpenAI(api_key=openai_key), os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    raise RuntimeError("Set GROQ_API_KEY or OPENAI_API_KEY in your environment")


def extract_metrics(filename: str, slides: list[dict[str, int | str]]) -> list[dict]:
    client, model = _client_and_model()
    response = client.chat.completions.create(
        model=model,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": (
                "Extract revenue, users/customers, and funding ask from the deck. "
                "Return JSON {metrics:[{name,value,unit_currency,slide_number,context}]}. "
                "Extract every distinct claim for revenue, users_customers, and funding_ask, including claims "
                "on different pages. Preserve time period and forecast/actual status in context. If a category "
                "is absent, include one record with value 'not stated', slide_number null, and explain it was "
                "not found. Never infer or invent. Context must contain a short exact quote from the cited page "
                "in double quotes."
            )},
            {"role": "user", "content": json.dumps(slides, ensure_ascii=False)},
        ],
    )
    data = json.loads(response.choices[0].message.content or "{}")
    by_number = {slide["slide_number"]: str(slide["text"]) for slide in slides}
    metrics = []
    allowed = {"revenue", "users_customers", "funding_ask"}
    for metric in data.get("metrics", []):
        if metric.get("name") not in allowed:
            continue
        page = metric.get("slide_number")
        context = str(metric.get("context", ""))
        # Keep citations grounded: discard a citation if the model returned an
        # invalid page or its quoted evidence does not occur on that page.
        quote = context.partition('"')[2].partition('"')[0]
        if page not in by_number or not quote or quote.casefold() not in by_number[page].casefold():
            metric["value"] = "not stated"
            metric["unit_currency"] = None
            metric["slide_number"] = None
            metric["context"] = "No verifiable supporting quote found in extracted slide text."
        metrics.append(metric)
    for name in allowed:
        if not any(metric.get("name") == name for metric in metrics):
            metrics.append({"name": name, "value": "not stated", "unit_currency": None,
                            "slide_number": None, "context": "No cited claim returned by the extractor."})
    return metrics


def explain_conflicts(slides: list[dict[str, int | str]], candidates: list[dict]) -> list[dict]:
    """Use the LLM to resolve same-metric numeric pairs; discard projections/time changes."""
    if not candidates:
        return []
    client, model = _client_and_model()
    response = client.chat.completions.create(
        model=model,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": (
                "Review numeric candidate pairs for contradictions in a pitch deck. "
                "Different time periods, units, currencies, actuals versus forecasts, and cumulative versus "
                "period totals are not contradictions when context resolves them. Return JSON "
                "{inconsistencies:[{category,explanation,evidence:[{slide_number,quote}]}]}. "
                "Only include unresolved conflicting claims about the same measure and comparable period. "
                "Evidence quotes must be exact snippets from the provided slides. Never invent."
            )},
            {"role": "user", "content": json.dumps({"slides": slides, "candidates": candidates}, ensure_ascii=False)},
        ],
    )
    data = json.loads(response.choices[0].message.content or "{}")
    by_number = {slide["slide_number"]: str(slide["text"]) for slide in slides}
    verified = []
    for finding in data.get("inconsistencies", []):
        evidence = finding.get("evidence", [])
        if len(evidence) < 2:
            continue
        if any(item.get("slide_number") not in by_number
               or not item.get("quote")
               or item["quote"].casefold() not in by_number[item["slide_number"]].casefold()
               for item in evidence):
            continue
        verified.append(finding)
    return verified

