# tools/retrieve.py
"""
Knowledge Base retrieval tool using API Gateway
"""

import os
import requests
from typing import Dict, Any, Optional
from dotenv import load_dotenv

from config import (
    DEFAULT_K,
    DEFAULT_SEARCH_TYPE,
    DEFAULT_COMPANY_FILTER,
    MIN_K,
    MAX_K
)

# Load environment
load_dotenv()

KB_API_URL = os.getenv("KB_API_URL")
KB_API_KEY = os.getenv("KB_API_KEY")


def get_retrieve_tool_spec() -> Dict[str, Any]:
    """Return tool specification for Bedrock Converse API"""
    return {
        "toolSpec": {
            "name": "retrieve_documents",
            "description": "Retrieve relevant documents from the knowledge base. Use this to find information from uploaded documents.",
            "inputSchema": {
                "json": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Search query - what to find in the documents"
                        },
                        "k": {
                            "type": "integer",
                            "description": f"Number of results to return ({MIN_K}-{MAX_K}, default: {DEFAULT_K})"
                        },
                        "search_type": {
                            "type": "string",
                            "enum": ["HYBRID", "SEMANTIC" ],
                            "description": f"Search type (default: {DEFAULT_SEARCH_TYPE})"
                        },
                        "company_name": {
                            "type": "string",
                            "description": "Filter by specific company name (optional)"
                        }
                    },
                    "required": ["query"]
                }
            }
        }
    }


def retrieve_documents(
    query: str,
    k: int = DEFAULT_K,
    search_type: str = DEFAULT_SEARCH_TYPE,
    company_name: Optional[str] = DEFAULT_COMPANY_FILTER
) -> Dict[str, Any]:
    """
    Retrieve documents from knowledge base
    
    Args:
        query: Search query
        k: Number of results
        search_type: HYBRID or SEMANTIC 
        company_name: Optional company filter
        
    Returns:
        Dict with status and results
    """
    if not KB_API_URL or not KB_API_KEY:
        return {
            "status": "error",
            "error": "Knowledge Base API not configured. Check .env file."
        }
    
    # Validate and normalize inputs
    k = max(MIN_K, min(k, MAX_K))
    search_type = search_type.upper()
    if search_type not in ["HYBRID", "SEMANTIC" ]:
        search_type = DEFAULT_SEARCH_TYPE
    
    # Build request
    payload = {
        "query": query,
        "k": k,
        "search_type": search_type
    }
    
    if company_name:
        payload["company_name"] = company_name
    
    headers = {
        "Content-Type": "application/json",
        "x-api-key": KB_API_KEY
    }
    
    try:
        response = requests.post(
            KB_API_URL,
            json=payload,
            headers=headers,
            timeout=30
        )
        
        response.raise_for_status()
        data = response.json()
        
        # Format results
        results = []
        for idx, result in enumerate(data.get("results", []), 1):
            results.append({
                "rank": idx,
                "text": result.get("text", ""),
                "score": result.get("score"),
                "metadata": result.get("metadata", {})
            })
        
        return {
            "status": "success",
            "query": query,
            "search_type": search_type,
            "k": k,
            "company_filter": company_name,
            "results_count": len(results),
            "results": results
        }
        
    except requests.exceptions.Timeout:
        return {
            "status": "error",
            "error": "Request timeout"
        }
    except requests.exceptions.HTTPError as e:
        return {
            "status": "error",
            "error": f"API error: {e.response.status_code}"
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e)
        }
    # tools/retrieve.py
from typing import List, Tuple

# -----------------------------
# Domain wrappers: tool specs
# -----------------------------

def _base_retrieval_schema() -> Dict[str, Any]:
    """Common input schema for all retrieval tools (Bedrock Converse toolSpec)."""
    return {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "שאילתת חיפוש - מה לחפש בדוחות"
            },
            "k": {
                "type": "integer",
                "description": f"מספר תוצאות להחזרה ({MIN_K}-{MAX_K}). אם לא נשלח, ישמש ברירת המחדל של הכלי."
            },
            "search_type": {
                "type": "string",
                "enum": ["HYBRID", "SEMANTIC"],
                "description": "סוג חיפוש. HYBRID משלב סמנטי + התאמת מילות מפתח; SEMANTIC מבוסס משמעות בלבד. "
                               "אם לא נשלח, ישמש ברירת המחדל של הכלי."
            },
            "company_name": {
                "type": "string",
                "description": "פילטר חובה למסמך יעד, בפורמט מאוחד של שם חברה + שנת דוח (לדוגמה: 'שופרסל2022'). "
                               "נועד למנוע ערבוב בין חברות/שנים."
            }
        },
        "required": ["query", "company_name"]
    }



def get_retrieve_business_tool_spec() -> Dict[str, Any]:
    return {
        "toolSpec": {
            "name": "retrieve_business",
            "description": "עדיפות חיפוש: פרקי 'תיאור עסקי' והסקירה הכללית על פעילות החברה בדוח השנתי (אך המידע עשוי להופיע גם בפרקים נוספים). "
                            "השתמש בכלי זה כדי לאתר ולהחזיר מידע שמסביר את פעילות הליבה של החברה: תחומי ומגזרי פעילות, מוצרים ושירותים, שווקים, "
                            "לקוחות וספקים מרכזיים, תחרות, חברות בנות/מבנה קבוצה ומודל עסקי. "
                            "שאלות לדוגמה: 'מה החברה עושה?', 'מהם תחומי הפעילות המרכזיים?', 'מי הלקוחות/הספקים העיקריים?', "
                            "'איך בנוי המודל העסקי של החברה?'. "
                            "החזר קטעים רלוונטיים עם מטא-דאטה (מסמך מקור + מספר עמוד/הפניה) כדי לאפשר ביסוס ראייתי וציטוט מדויק."
                            "אם לא נמצאו קטעים מספקים או שאין ראיות חד-משמעיות, אל תסיק מסקנות ואל תשלים מידע. "
                            "במקום זאת, החזר בפלט הכלי שדה gaps הכולל: מה הנתון החסר (למשל שם חברה/שנה/מונח מדויק/סעיף), למה הוא נחוץ, ורמת חומרה.",
            "inputSchema": {"json": _base_retrieval_schema()}
        }
    }


def get_retrieve_directors_report_tool_spec() -> Dict[str, Any]:
    return {
        "toolSpec": {
            "name": "retrieve_directors_report",
            "description": "עדיפות חיפוש: פרקי 'דוח הדירקטוריון' / 'הסברי הדירקטוריון' ודיון הנהלה בתוצאות (אך ייתכן שהמידע מופיע גם בסיכונים, "
                           "ביאורים או פרקים אחרים). "
                           "השתמש בכלי זה כדי לאתר ולהחזיר ניתוח איכותי של הנהלת החברה לגבי ביצועי השנה: הסברים לשינויים בהכנסות/רווחיות/תזרים, "
                           "מגמות עסקיות, השפעות מאקרו/ענף, אירועים מהותיים, ותיאור צעדים אסטרטגיים או תפעוליים. "
                           "שאלות לדוגמה: 'למה ההכנסות עלו/ירדו?', 'איזה גורמים השפיעו על התוצאות?', "
                           "'איך ההנהלה מסבירה את השינוי ברווחיות?'. "
                            "החזר קטעים רלוונטיים עם מטא-דאטה (מסמך מקור + מספר עמוד/הפניה) כדי לאפשר אימות מהיר על ידי משתמש מקצועי."
                            "אם לא נמצאו קטעים מספקים או שאין ראיות חד-משמעיות, אל תסיק מסקנות ואל תשלים מידע. "
                            "במקום זאת, החזר בפלט הכלי שדה gaps הכולל: מה הנתון החסר (למשל שם חברה/שנה/מונח מדויק/סעיף), למה הוא נחוץ, ורמת חומרה.",
            "inputSchema": {"json": _base_retrieval_schema()}
        }
    }


def get_retrieve_financials_tool_spec() -> Dict[str, Any]:
    return {
        "toolSpec": {
            "name": "retrieve_financials",
            "description":"עדיפות חיפוש: הדוחות הכספיים, הביאורים והמדיניות החשבונאית בדוח השנתי (אך מספרים/הבהרות עשויים להופיע גם בדוח הדירקטוריון "
                            "או בפרקי סיכונים). "
                            "השתמש בכלי זה כדי לאתר ולהחזיר מידע כספי מדויק: דוח רווח והפסד, דוח על המצב הכספי (מאזן), דוח תזרים מזומנים, "
                            "שינויים בהון, ביאורים לפי IFRS, סעיפים חשבונאיים מהותיים, חוב פיננסי, נזילות, חשיפות, התחייבויות ואומדנים משמעותיים. "
                            "שאלות לדוגמה: 'מה היה תזרים המזומנים מפעילות שוטפת?', 'מה רמת החוב וההתחייבויות?', "
                            "'איזה שינוי מהותי היה במדיניות החשבונאית/ביאור מסוים?'. "
                            "חשוב: אל תבצע חישובים או הסקות מספריות בעצמך. אם נדרש חישוב (כמו שיעור שינוי, יחס פיננסי, הפרש בין שני סכומים וכו׳) "
                            "יש להשתמש אך ורק בכלי calculator. "
                            "החזר קטעים רלוונטיים עם מטא-דאטה (מסמך מקור + מספר עמוד/הפניה) כדי לאפשר ציטוט מדויק והצלבה מהירה."
                            "אם לא נמצאו קטעים מספקים או שאין ראיות חד-משמעיות, אל תסיק מסקנות ואל תשלים מידע. "
                            "במקום זאת, החזר בפלט הכלי שדה gaps הכולל: מה הנתון החסר (למשל שם חברה/שנה/מונח מדויק/סעיף), למה הוא נחוץ, ורמת חומרה.",
            "inputSchema": {"json": _base_retrieval_schema()}
        }
    }


def get_retrieve_risks_tool_spec() -> Dict[str, Any]:
    return {
        "toolSpec": {
            "name": "retrieve_risks",
            "description":  "עדיפות חיפוש: פרקי 'גורמי סיכון' וטבלאות/תיאורי סיכונים בדוח השנתי (אך סיכונים מסוימים עשויים להופיע גם בביאורים פיננסיים "
                            "או בפרקי רגולציה ומשפט). "
                            "השתמש בכלי זה כדי לאתר ולהחזיר גילויי סיכונים מהותיים שהחברה מדווחת עליהם: סיכוני מאקרו וענף, תחרות, רגולציה/חקיקה, "
                            "מימון ונזילות, מטבע/ריבית, תפעול, טכנולוגיה וסייבר, תלות בצדדים שלישיים ואי-ודאות. "
                             "שאלות לדוגמה: 'מהם גורמי הסיכון המרכזיים של החברה?', 'איזה סיכונים הוגדרו כמהותיים?', "
                             "'מה החברה כתבה על סיכון נזילות/סייבר/רגולציה?'. "
                             "החזר קטעים רלוונטיים עם מטא-דאטה (מסמך מקור + מספר עמוד/הפניה) כדי לאפשר בקרה והסקת מסקנות בצורה מבוססת ראיות."
                             "אם לא נמצאו קטעים מספקים או שאין ראיות חד-משמעיות, אל תסיק מסקנות ואל תשלים מידע. "
                             "במקום זאת, החזר בפלט הכלי שדה gaps הכולל: מה הנתון החסר (למשל שם חברה/שנה/מונח מדויק/סעיף), למה הוא נחוץ, ורמת חומרה.",
            "inputSchema": {"json": _base_retrieval_schema()}
        }
    }


def get_retrieve_regulatory_legal_tool_spec() -> Dict[str, Any]:
    return {
        "toolSpec": {
            "name": "retrieve_regulatory_legal",
            "description":
                            "עדיפות חיפוש: פרקים העוסקים בהליכים משפטיים, רגולציה וציות בדוח השנתי (אך פרטים משפטיים/רגולטוריים עשויים להופיע גם "
                            "בגורמי סיכון, בדוח הדירקטוריון או בביאורים). "
                            "השתמש בכלי זה כדי לאתר ולהחזיר מידע על חשיפות משפטיות ורגולטוריות כפי שהחברה מדווחת: תביעות והליכים, אכיפה מנהלית, קנסות, "
                            "חקירות, רגולטורים רלוונטיים, אי-ציות/עמידה בהוראות דין, והשלכות אפשריות על פעילות החברה. "
                            "שאלות לדוגמה: 'האם קיימים הליכים משפטיים מהותיים?', 'האם החברה דיווחה על קנס/אכיפה?', "
                            "'אילו רגולציות מרכזיות משפיעות על החברה?'. "
                            "החזר קטעים רלוונטיים עם מטא-דאטה (מסמך מקור + מספר עמוד/הפניה) כדי לאפשר אימות מקור והערכת מהותיות."
                            "אם לא נמצאו קטעים מספקים או שאין ראיות חד-משמעיות, אל תסיק מסקנות ואל תשלים מידע. "
                            "במקום זאת, החזר בפלט הכלי שדה gaps הכולל: מה הנתון החסר (למשל שם חברה/שנה/מונח מדויק/סעיף), למה הוא נחוץ, ורמת חומרה.",
            "inputSchema": {"json": _base_retrieval_schema()}
        }
    }


def get_retrieve_governance_tool_spec() -> Dict[str, Any]:
    return {
        "toolSpec": {
            "name": "retrieve_governance",
            "description":
                            "עדיפות חיפוש: פרקי 'ממשל תאגידי', 'דירקטוריון', 'בקרה פנימית' ותגמול בדוח השנתי (אך מידע רלוונטי יכול להופיע גם בדוח הדירקטוריון "
                            "או בהערות לדוחות הכספיים). "
                            "השתמש בכלי זה כדי לאתר ולהחזיר מידע על מבנה הממשל התאגידי ומנגנוני פיקוח: הרכב דירקטוריון וועדות, תגמול נושאי משרה, "
                            "רואה חשבון מבקר, בקרות פנימיות, ניהול סיכונים ארגוני, נהלים ומדיניות. "
                            "שאלות לדוגמה: 'מה מבנה הדירקטוריון והוועדות?', 'מה מדיניות התגמול?', 'האם קיימת הצהרת בקרה פנימית?'. "
                            "החזר קטעים רלוונטיים עם מטא-דאטה (מסמך מקור + מספר עמוד/הפניה) כדי לאפשר בדיקה, מעקב והצלבת ממצאים."
                            "אם לא נמצאו קטעים מספקים או שאין ראיות חד-משמעיות, אל תסיק מסקנות ואל תשלים מידע. "
                            "במקום זאת, החזר בפלט הכלי שדה gaps הכולל: מה הנתון החסר (למשל שם חברה/שנה/מונח מדויק/סעיף), למה הוא נחוץ, ורמת חומרה.",
            "inputSchema": {"json": _base_retrieval_schema()}
        }
    }

def get_retrieve_multi_domain_tool_spec() -> Dict[str, Any]:
    schema = _base_retrieval_schema()
    # extend schema with domains + k_per_domain
    schema["properties"]["domains"] = {
        "type": "array",
        "items": {
            "type": "string",
            "enum": ["BUSINESS", "DIRECTORS_REPORT", "FINANCIALS", "RISKS", "REGULATORY_LEGAL", "GOVERNANCE"]
        },
        "description":
  "עדיפות שימוש: כאשר השאלה דורשת הצלבה בין תחומים שונים בדוח השנתי, או כשלא ברור מראש באיזה פרק המידע נמצא. "
  "כלי זה מבצע חיפוש מקביל במספר דומיינים שנבחרו (עד שני דומיינים בלבד לצמצום עלויות), מאחד את התוצאות ומסיר כפילויות. "
  "השתמש בכלי זה כדי לאתר מידע שחוצה פרקים—לדוגמה: סיכון והשלכותיו הכספיות, הליך משפטי שמופיע גם בסיכונים, "
  "או נושא ממשל תאגידי שמקושר להסברי ההנהלה. "
  "שאלות לדוגמה: 'מה הסיכון הרגולטורי ומה ההשפעה האפשרית שלו?', "
  "'אילו תביעות משפטיות מתוארות ומה נאמר עליהן גם בפרק גורמי הסיכון?', "
  "'מה הקשר בין שינוי אסטרטגי בדוח הדירקטוריון לבין נתונים כספיים מרכזיים?'. "
  "הנחיית מטא-דאטה: החזר קטעים רלוונטיים עם מטא-דאטה מלא (מסמך מקור + מספר עמוד/הפניה) כדי לאפשר אימות מהיר והצלבה. "
  "אם לא נמצאו קטעים מספקים או שאין ראיות חד-משמעיות, אל תשלים מידע—החזר בפלט הכלי שדה gaps המפרט מה חסר, למה זה נחוץ, "
  "ורמת חומרה."

    }
    schema["properties"]["k_per_domain"] = {
        "type": "integer",
        "description": f"Results per domain ({MIN_K}-{MAX_K}). Default: 4"
    }
    schema["required"] = ["query", "domains"]
    return {
        "toolSpec": {
            "name": "retrieve_multi_domain",
            "description": "Retrieve across up to 2 domains for cross-domain questions, then merge and deduplicate results.",
            "inputSchema": {"json": schema}
        }
    }
def _apply_defaults(k: Optional[int], search_type: Optional[str], default_k: int, default_search_type: str) -> Tuple[int, str]:
    kk = default_k if k is None else k
    st = (default_search_type if not search_type else search_type).upper()
    if st not in ["HYBRID", "SEMANTIC"]:
        st = default_search_type
    kk = max(MIN_K, min(kk, MAX_K))
    return kk, st


def _shape_query(user_query: str, anchors: List[str]) -> str:
    # Keep it simple and stable. New lines help hybrid retrieval.
    return f"{user_query}\n" + " | ".join(anchors)


def retrieve_business(query: str, k: int = None, search_type: str = None, company_name: Optional[str] = DEFAULT_COMPANY_FILTER) -> Dict[str, Any]:
    anchors = ["תיאור עסקי", "תחומי פעילות", "מגזרי פעילות", "לקוחות", "ספקים", "תחרות", "פעילות החברה", "מוצרים ושירותים"]
    kk, st = _apply_defaults(k, search_type, default_k=8, default_search_type="SEMANTIC")
    shaped = _shape_query(query, anchors)
    return retrieve_documents(query=shaped, k=kk, search_type=st, company_name=company_name)


def retrieve_directors_report(query: str, k: int = None, search_type: str = None, company_name: Optional[str] = DEFAULT_COMPANY_FILTER) -> Dict[str, Any]:
    anchors = ["דוח הדירקטוריון", "הסברי הדירקטוריון", "ניתוח תוצאות הפעילות", "סביבה כלכלית", "מגמות", "השפעת גורמים חיצוניים", "דיון ההנהלה"]
    kk, st = _apply_defaults(k, search_type, default_k=10, default_search_type="SEMANTIC")
    shaped = _shape_query(query, anchors)
    return retrieve_documents(query=shaped, k=kk, search_type=st, company_name=company_name)


def retrieve_financials(query: str, k: int = None, search_type: str = None, company_name: Optional[str] = DEFAULT_COMPANY_FILTER) -> Dict[str, Any]:
    anchors = ["דוחות כספיים", "דוח רווח והפסד", "דוח על המצב הכספי", "מאזן", "תזרים מזומנים", "ביאורים", "IFRS", "אלפי ש\"ח", "מיליוני ש\"ח"]
    kk, st = _apply_defaults(k, search_type, default_k=6, default_search_type="HYBRID")
    shaped = _shape_query(query, anchors)
    return retrieve_documents(query=shaped, k=kk, search_type=st, company_name=company_name)


def retrieve_risks(query: str, k: int = None, search_type: str = None, company_name: Optional[str] = DEFAULT_COMPANY_FILTER) -> Dict[str, Any]:
    anchors = ["גורמי סיכון", "טבלת סיכונים", "מידת השפעה", "סיכונים מאקרו", "סיכונים ענפיים", "תחרותיות", "חקיקה ורגולציה", "אי-ודאות"]
    kk, st = _apply_defaults(k, search_type, default_k=6, default_search_type="HYBRID")
    shaped = _shape_query(query, anchors)
    return retrieve_documents(query=shaped, k=kk, search_type=st, company_name=company_name)


def retrieve_regulatory_legal(query: str, k: int = None, search_type: str = None, company_name: Optional[str] = DEFAULT_COMPANY_FILTER) -> Dict[str, Any]:
    anchors = ["הליך משפטי", "תביעה", "קנס", "אכיפה", "ציות", "רגולציה", "הוראות הדין", "רשות ניירות ערך", "הגבלים עסקיים"]
    kk, st = _apply_defaults(k, search_type, default_k=8, default_search_type="HYBRID")
    shaped = _shape_query(query, anchors)
    return retrieve_documents(query=shaped, k=kk, search_type=st, company_name=company_name)


def retrieve_governance(query: str, k: int = None, search_type: str = None, company_name: Optional[str] = DEFAULT_COMPANY_FILTER) -> Dict[str, Any]:
    anchors = ["ממשל תאגידי", "דירקטוריון", "ועדת ביקורת", "תגמול", "נושאי משרה", "רואה חשבון מבקר", "בקרה פנימית", "נהלים"]
    kk, st = _apply_defaults(k, search_type, default_k=8, default_search_type="HYBRID")
    shaped = _shape_query(query, anchors)
    return retrieve_documents(query=shaped, k=kk, search_type=st, company_name=company_name)

def _dedupe_results(results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Deduplicate by (source-uri, page-number, text-prefix) to reduce repeats."""
    seen = set()
    deduped = []
    for r in results:
        md = r.get("metadata", {}) or {}
        uri = md.get("x-amz-bedrock-kb-source-uri")
        page = md.get("x-amz-bedrock-kb-document-page-number")
        text = (r.get("text") or "").strip()
        key = (uri, page, text[:80])
        if key in seen:
            continue
        seen.add(key)
        deduped.append(r)
    return deduped

def retrieve_multi_domain(
    query: str,
    domains: List[str],
    k_per_domain: int = 4,
    k: int = None,  # optional overall cap
    search_type: str = None,
    company_name: Optional[str] = DEFAULT_COMPANY_FILTER
) -> Dict[str, Any]:
    """
    Retrieve across up to 2 domains, merge and dedupe.
    """
    if not domains:
        return {"status": "error", "error": "domains is required"}

    domains = [d.upper() for d in domains]
    # Production guardrail: max 2 domains
    domains = domains[:2]

    kpd = max(MIN_K, min(k_per_domain, MAX_K))
    st = (search_type or "HYBRID").upper()
    if st not in ["HYBRID", "SEMANTIC"]:
        st = "HYBRID"

    domain_funcs = {
        "BUSINESS": retrieve_business,
        "DIRECTORS_REPORT": retrieve_directors_report,
        "FINANCIALS": retrieve_financials,
        "RISKS": retrieve_risks,
        "REGULATORY_LEGAL": retrieve_regulatory_legal,
        "GOVERNANCE": retrieve_governance,
    }

    merged: List[Dict[str, Any]] = []
    per_domain_meta = []

    for d in domains:
        fn = domain_funcs.get(d)
        if not fn:
            continue
        out = fn(query=query, k=kpd, search_type=st, company_name=company_name)
        per_domain_meta.append({"domain": d, "status": out.get("status"), "results_count": out.get("results_count", 0)})
        merged.extend(out.get("results", []) or [])

    merged = _dedupe_results(merged)

    # Optional overall cap
    if k is not None:
        kk = max(MIN_K, min(int(k), MAX_K))
        merged = merged[:kk]

    return {
        "status": "success",
        "query": query,
        "search_type": st,
        "company_filter": company_name,
        "domains": domains,
        "k_per_domain": kpd,
        "results_count": len(merged),
        "results": merged,
        "debug": {"per_domain": per_domain_meta}
    }
