from typing import Dict, Any, List, Optional

def get_citation_formatter_tool_spec() -> Dict[str, Any]:
    return {
        "toolSpec": {
            "name": "citation_formatter",
            "description": (
                "מטרת הכלי: לנרמל ולנסח ציטוטים (citations) באופן אחיד מתוך ראיות שנשלפו מהדוחות.\n"
                "הכלי לא מחפש מידע חדש ולא מסיק מסקנות; הוא רק מעבד evidence קיימת.\n"
                "כללי עבודה:\n"
                "- שומר company_name כפי שניתן (לדוגמה: 'שופרסל2022').\n"
                "- אם קיים page במסמך—מייצר ציטוט בפורמט: (company_name, עמ׳ X).\n"
                "- אם page לא זמין—מייצר ציטוט: (company_name, עמ׳ לא זמין).\n"
                "- מבצע דה-דופליקציה לראיות דומות (לפי source_uri+page+תחילת excerpt).\n"
                "שימוש מומלץ: לאחר retrieval ולפני ניסוח התשובה, כדי להבטיח עקביות ציטוטים."
            ),
            "inputSchema": {
                "json": {
                    "type": "object",
                    "properties": {
                        "company_name": {
                            "type": "string",
                            "description": "מזהה הדוח בפורמט המאוחד (שם חברה + שנה). לדוגמה: 'שופרסל2022'."
                        },
                        "evidence_items": {
                            "type": "array",
                            "description": "רשימת ראיות שהתקבלו מכלי retrieval (טקסט + מטא-דאטה).",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "excerpt": {"type": "string", "description": "קטע טקסט תומך (קצר)."},
                                    "page": {"type": ["integer", "null"], "description": "מספר עמוד אם קיים."},
                                    "source_uri": {"type": ["string", "null"], "description": "URI למסמך אם קיים."},
                                    "label": {"type": ["string", "null"], "description": "תיאור קצר למה הראיה (אופציונלי)."}
                                },
                                "required": ["excerpt"]
                            }
                        },
                        "style": {
                            "type": "string",
                            "enum": ["PAREN_HE", "BRACKET_EN"],
                            "description": "סגנון ציטוט. PAREN_HE: (שופרסל2022, עמ׳ 218). BRACKET_EN: [Shufersal2022 | p.218].",
                            "default": "PAREN_HE"
                        },
                        "max_excerpt_chars": {
                            "type": "integer",
                            "description": "הגבלת אורך excerpt להחזרה (לקריאות).",
                            "default": 260
                        }
                    },
                    "required": ["company_name", "evidence_items"]
                }
            }
        }
    }
def citation_formatter(
    company_name: str,
    evidence_items: List[Dict[str, Any]],
    style: str = "PAREN_HE",
    max_excerpt_chars: int = 260
) -> Dict[str, Any]:
    def fmt(page: Optional[int]) -> str:
        if style == "BRACKET_EN":
            return f"[{company_name} | p.{page}]" if page is not None else f"[{company_name} | p.N/A]"
        # PAREN_HE
        return f"({company_name}, עמ׳ {page})" if page is not None else f"({company_name}, עמ׳ לא זמין)"

    # dedupe
    seen = set()
    formatted = []
    citations = []

    for item in evidence_items:
        excerpt = (item.get("excerpt") or "").strip()
        page = item.get("page")
        uri = item.get("source_uri")
        label = item.get("label")

        key = (uri, page, excerpt[:80])
        if key in seen:
            continue
        seen.add(key)

        if len(excerpt) > max_excerpt_chars:
            excerpt = excerpt[:max_excerpt_chars].rstrip() + "…"

        citation = fmt(page)
        citations.append(citation)

        formatted.append({
            "excerpt": excerpt,
            "page": page,
            "source_uri": uri,
            "label": label,
            "citation": citation
        })

    # de-dup citations too
    citations_unique = []
    cseen = set()
    for c in citations:
        if c in cseen:
            continue
        cseen.add(c)
        citations_unique.append(c)

    return {
        "status": "success",
        "company_name": company_name,
        "style": style,
        "evidence_count_in": len(evidence_items),
        "evidence_count_out": len(formatted),
        "citations": citations_unique,
        "formatted_evidence": formatted
    }
