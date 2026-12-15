"""Synthetic arguments for the in-process MCP tests."""

QUESTION = "What notice is required before terminating a tenancy?"
SKILL = "user-supplied-test-value"

WRITE_SAMPLES = {
    "ask_research_question": {
        "input": QUESTION,
        "jurisdiction": "us",
        "locale": "en",
        "research_skill": SKILL,
    },
    "prepare_document_upload": {
        "file_name": "brief.pdf",
        "size": 123456789,
        "file_type": "application/pdf",
    },
    "analyze_with_vincent": {"workflow": "sample-workflow"},
    "continue_conversation": {"conversation_id": "conversation-1", "input": "Continue"},
    "resolve_conversation_action": {"conversation_id": "conversation-1", "kind": "approval"},
    "start_authority_match": {"file_id": "file-1"},
}

PROMPT_SAMPLES = {
    "authority_search_memo": {
        "question": QUESTION,
        "jurisdiction_name": "New York",
        "max_documents": "3",
    },
    "cite_check_filing": {
        "file_name": "brief.pdf",
        "size_bytes": "123456789",
        "file_type": "application/pdf",
    },
    "vincent_research_assignment": {
        "question": QUESTION,
        "jurisdiction_name": "New York",
        "research_skill": SKILL,
        "locale": "en",
        "related_jurisdiction_name": "Vermont",
    },
    "vincent_workflow_run": {
        "question": QUESTION,
        "workflow_name": "sample-workflow",
        "file_ids": '["file-1", "file-2"]',
        "country": "US",
        "sub_jurisdiction": "New York",
    },
    "multi_jurisdiction_comparison": {
        "question": QUESTION,
        "jurisdiction_names": "New York, Vermont",
    },
}
