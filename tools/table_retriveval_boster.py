import re
from typing import Dict, Any, List, Optional
from .retrieve import retrieve_financials, retrieve_risks


def get_table_retrieval_booster_tool_spec() -> Dict[str, Any]:
    return {
        "toolSpec": {
            "name": "table_retrieval_booster",
            "description": (
                "מטרת הכלי: שיפור שליפת מידע מטבלאות בדוחות שנתיים (מאזן/תזרים/התחייבויות/לוחות פירעון וכו')."
                "הכלי לא מבצע חישובים; הוא רק מבצע שליפה ממוקדת ומחזיר מקטעים שמתאימים לעבודה עם טבלאות."
                "עקרון פעולה:"
                "- מזהה את סוג הטבלה המבוקשת (table_type)"
                "- מוסיף מילות עוגן יציבות בעברית ובמונחי דוחות כדי להגדיל Recall."
                "- מפעיל retrieval מתאים (לרוב retrieve_financials) ומחזיר תוצאות עם עדיפות למקטעים טבלאיים."
                "הערה: אם נדרשים חישובים/יחסים — לבצע רק באמצעות calculator לאחר חילוץ מספרים מפורשים."
            ),
            "inputSchema": {
                "json": {
                    "type": "object",
                    "properties": {
                        "company_name": {
                            "type": "string",
                            "description": "מזהה הדוח (שם חברה + שנה), לדוגמה: 'שופרסל2022'."
                        },
                        "table_type": {
                            "type": "string",
                            "enum": [
                                "BALANCE_SHEET",
                                "CASH_FLOW",
                                "INCOME_STATEMENT",
                                "DEBT_MATURITY",
                                "LIQUIDITY",
                                "RISK_TABLE",
                                "OTHER"
                            ],
                            "description": "סוג הטבלה המבוקשת."
                        },
                        "query": {
                            "type": "string",
                            "description": "מה מחפשים בתוך הטבלה (למשל: 'מזומנים ושווי מזומנים', 'מזומנים נטו ששימשו לפעילות השקעה')."
                        },
                        "k": {
                            "type": "integer",
                            "description": "מספר תוצאות להחזרה.",
                            "default": 6
                        },
                        "search_type": {
                            "type": "string",
                            "enum": ["HYBRID", "SEMANTIC"],
                            "description": "סוג חיפוש.",
                            "default": "HYBRID"
                        }
                    },
                    "required": ["company_name", "table_type", "query"]
                }
            }
        }
    }
from typing import Dict, Any, List
from .retrieve import (
    retrieve_financials,
    retrieve_risks,
)

_TABLE_ANCHORS = {
    "BALANCE_SHEET": [
        "דוח על המצב הכספי", "מאזן", "נכסים שוטפים", "התחייבויות שוטפות",
        "ביאור", "מיליוני ש\"ח", "אלפי ש\"ח"
    ],
    "CASH_FLOW": [
        "דוח תזרימי מזומנים", "מזומנים נטו", "שימשו לפעילות", "נבעו מפעילות",
        "פעילות שוטפת", "פעילות השקעה", "פעילות מימון", "מיליוני ש\"ח"
    ],
    "INCOME_STATEMENT": [
        "דוח רווח והפסד", "הכנסות", "רווח תפעולי", "רווח נקי", "עלות המכר",
        "מיליוני ש\"ח"
    ],
    "DEBT_MATURITY": [
        "לוח סילוקין", "לוח פירעון", "מח\"מ", "אגרות חוב", "פירעון", "חלויות",
        "תאגידים בנקאיים", "ריבית", "קרן"
    ],
    "LIQUIDITY": [
        "סיכון נזילות", "נזילות", "מקורות מימון", "מסגרות אשראי",
        "מזומנים ושווי מזומנים", "פיקדונות", "חלויות שוטפות"
    ],
    "RISK_TABLE": [
        "טבלת סיכונים", "גורמי סיכון", "מידת השפעה", "הסתברות", "סיכון מאקרו",
        "סיכון ענפי"
    ],
    "OTHER": []
}

def table_retrieval_booster(
    company_name: str,
    table_type: str,
    query: str,
    k: int = 6,
    search_type: str = "HYBRID"
) -> Dict[str, Any]:
    anchors = _TABLE_ANCHORS.get(table_type, [])
    shaped_query = query.strip()
    if anchors:
        shaped_query = shaped_query + "\n" + " | ".join(anchors)

    # route by type
    if table_type == "RISK_TABLE":
        out = retrieve_risks(query=shaped_query, k=k, search_type=search_type, company_name=company_name)
    else:
        out = retrieve_financials(query=shaped_query, k=k, search_type=search_type, company_name=company_name)

    # Add a small "table-friendly" hint: keep top chunks that look table-like
    # heuristic: contains many numbers or multiple year columns
    results = out.get("results", []) or []
    table_like = []
    for r in results:
        text = (r.get("text") or "")
        score = 0
        if "2022" in text or "2021" in text:
            score += 1
        if len(re.findall(r"\d", text)) > 40:
            score += 1
        if "מיליוני" in text or "אלפי" in text:
            score += 1
        if score >= 2:
            table_like.append(r)

    # fallback: if none matched, keep original results
    chosen = table_like if table_like else results

    return {
        "status": "success",
        "company_filter": company_name,
        "table_type": table_type,
        "query": query,
        "shaped_query": shaped_query,
        "search_type": search_type,
        "k": k,
        "results_count": len(chosen),
        "results": chosen,
        "debug": {
            "original_results_count": len(results),
            "table_like_count": len(table_like),
            "anchors_used": anchors
        }
    }
