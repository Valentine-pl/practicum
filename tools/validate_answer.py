from typing import Dict, Any, List, Optional

def get_validate_answer_consistency_tool_spec() -> Dict[str, Any]:
    return {
        "toolSpec": {
            "name": "validate_answer_consistency",
            "description": (
                "מטרת הכלי: לבצע בדיקת איכות (QA) לתשובה שנכתבה לפני שליחתה למשתמש.\n"
                "הכלי לא מחפש מידע חדש ולא מבצע retrieval. הוא רק בודק עקביות בין:\n"
                "- הטקסט של התשובה (answer_text)\n"
                "- הראיות והציטוטים שנאספו (citations / formatted_evidence)\n\n"
                "הכלי מזהה בעיות נפוצות בדוחות שנתיים:\n"
                "1) מספרים ללא ציטוט מקור (company_name + עמוד).\n"
                "2) חוסר ביחידות (₪ / אלפי ₪ / מיליוני ₪).\n"
                "3) סימן שלילי לא נשמר: מספר שמופיע בסוגריים במקור (למשל (76)) אך הוצג ללא סוגריים.\n"
                "4) ערבוב חברות/שנים: ציטוטים שאינם תואמים ל-company_name המבוקש.\n\n"
                "פלט הכלי מחזיר PASS/WARN/FAIL עם רשימת בעיות לתיקון.\n"
                "שימוש מומלץ: להריץ ממש לפני 'FINAL RESPONSE'. אם status=FAIL—יש לתקן לפני שליחה."
            ),
            "inputSchema": {
                "json": {
                    "type": "object",
                    "properties": {
                        "company_name": {
                            "type": "string",
                            "description": "מזהה הדוח בפורמט המאוחד (שם חברה + שנה). לדוגמה: 'שופרסל2022'."
                        },
                        "answer_text": {
                            "type": "string",
                            "description": "הטיוטה המלאה של התשובה שהמודל עומד להחזיר למשתמש."
                        },
                        "citations": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "רשימת ציטוטים בפורמט אחיד, למשל: '(שופרסל2022, עמ׳ 151)'."
                        },
                        "formatted_evidence": {
                            "type": "array",
                            "description": "ראיות לאחר עיבוד/נירמול (למשל מה-tool citation_formatter).",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "excerpt": {"type": "string"},
                                    "page": {"type": ["integer", "null"]},
                                    "citation": {"type": "string"},
                                    "source_uri": {"type": ["string", "null"]}
                                },
                                "required": ["excerpt", "citation"]
                            }
                        },
                        "require_units": {
                            "type": "boolean",
                            "description": "אם true: דורש שהיחידות יופיעו בתשובה (מיליוני/אלפי/₪).",
                            "default": True
                        }
                    },
                    "required": ["company_name", "answer_text", "citations"]
                }
            }
        }
    }
import re
from typing import Dict, Any, List, Optional

def validate_answer_consistency(
    company_name: str,
    answer_text: str,
    citations: List[str],
    formatted_evidence: Optional[List[Dict[str, Any]]] = None,
    require_units: bool = True
) -> Dict[str, Any]:
    issues = []
    warnings = []

    # -----------------------
    # Helper checks
    # -----------------------
    def has_any_citation(text: str) -> bool:
        return any(c in text for c in citations)

    def contains_units(text: str) -> bool:
        unit_keywords = ["מיליוני", "אלפי", "ש״ח", "₪"]
        return any(u in text for u in unit_keywords)

    # find numbers (simple heuristic)
    # catches: 631, 1,319, (76), 60%, 550
    number_patterns = re.findall(r"\(?\d{1,3}(?:,\d{3})*\)?%?", answer_text)

    # -----------------------
    # Rule 1: citations exist at all
    # -----------------------
    if not citations:
        issues.append({
            "type": "MISSING_CITATIONS_LIST",
            "severity": "fail",
            "message": "לא התקבלה רשימת citations לבדיקה. אי אפשר לוודא מקורות."
        })
    else:
        # Rule 1.1: citations must match company_name
        wrong_company = [c for c in citations if company_name not in c]
        if wrong_company:
            issues.append({
                "type": "CITATION_COMPANY_MISMATCH",
                "severity": "fail",
                "message": f"נמצאו citations שאינם תואמים ל-company_name={company_name}.",
                "examples": wrong_company[:3]
            })

    # -----------------------
    # Rule 2: numbers require citations (heuristic)
    # -----------------------
    if number_patterns:
        # If there are numbers but no citation appears anywhere in answer -> FAIL
        if not has_any_citation(answer_text):
            issues.append({
                "type": "NUMBERS_WITHOUT_ANY_CITATION_IN_TEXT",
                "severity": "fail",
                "message": "התשובה כוללת מספרים אך לא מופיע בה אף ציטוט (company_name+עמוד)."
            })
        else:
            # stronger check: encourage citation near numbers
            # (not a hard fail, because advanced parsing is complex)
            warnings.append({
                "type": "NUMBERS_CITATION_PROXIMITY_CHECK",
                "severity": "warn",
                "message": "המערכת זיהתה מספרים בתשובה. מומלץ לוודא שליד כל מספר מופיע ציטוט רלוונטי."
            })

    # -----------------------
    # Rule 3: units required
    # -----------------------
    if require_units and number_patterns:
        if not contains_units(answer_text):
            warnings.append({
                "type": "UNITS_NOT_MENTIONED",
                "severity": "warn",
                "message": "נמצאו מספרים בתשובה אך לא זוהו יחידות (₪/ש״ח/מיליוני/אלפי). מומלץ לציין יחידות."
            })

    # -----------------------
    # Rule 4: parentheses sign consistency
    # -----------------------
    # If evidence includes parentheses numbers like "(76)" and answer has "76" without parentheses -> FAIL/WARN
    if formatted_evidence:
        evidence_text = " ".join([e.get("excerpt", "") for e in formatted_evidence])
        neg_nums = set(re.findall(r"\(\d{1,3}(?:,\d{3})*\)", evidence_text))  # e.g. (76)
        for neg in neg_nums:
            plain = neg.strip("()")
            if plain in answer_text and neg not in answer_text:
                issues.append({
                    "type": "NEGATIVE_NUMBER_PARENTHESES_LOST",
                    "severity": "fail",
                    "message": f"נראה שמספר שלילי הופיע במקור כ-{neg} אך בתשובה מופיע כ-{plain} ללא סוגריים."
                })

    # -----------------------
    # Final status
    # -----------------------
    status = "PASS"
    if any(i["severity"] == "fail" for i in issues):
        status = "FAIL"
    elif warnings:
        status = "WARN"

    return {
        "status": "success",
        "validation_status": status,
        "company_name": company_name,
        "numbers_detected": len(number_patterns),
        "issues": issues,
        "warnings": warnings,
        "recommendation": (
            "אם validation_status=FAIL — לתקן את התשובה ולהריץ שוב לפני שליחה. "
            "אם WARN — מומלץ לתקן לשיפור איכות, אך ניתן להמשיך."
        )
    }
