# tools/__init__.py
"""
Tools package for RAG Agent
"""

# tools/__init__.py
from .calculator import get_calculator_tool_spec, execute_calculator
from .citation_formatter import get_citation_formatter_tool_spec ,citation_formatter
from .validate_answer import get_validate_answer_consistency_tool_spec, validate_answer_consistency
from .table_retriveval_boster import get_table_retrieval_booster_tool_spec, table_retrieval_booster 


from .retrieve import (
    # existing
    get_retrieve_tool_spec,
    retrieve_documents,

    # new tool specs
    get_retrieve_business_tool_spec,
    get_retrieve_directors_report_tool_spec,
    get_retrieve_financials_tool_spec,
    get_retrieve_risks_tool_spec,
    get_retrieve_regulatory_legal_tool_spec,
    get_retrieve_governance_tool_spec,
    get_retrieve_multi_domain_tool_spec,

    # new executions
    retrieve_business,
    retrieve_directors_report,
    retrieve_financials,
    retrieve_risks,
    retrieve_regulatory_legal,
    retrieve_governance,
    retrieve_multi_domain,
)
