"""Guided legal research. Rendering a prompt never submits a question or a file."""

import json
from typing import Annotated

from mcp.server import MCPServer
from pydantic import Field, Json

from vlex_mcp.catalog import (
    FIRST_PAGE,
    MAX_FILE_BYTES,
    MAX_LIMIT,
    MESSAGE_LIMIT,
    SEARCH_LIMIT,
    WORKFLOW_LIMIT,
)

Question = Annotated[str, Field(pattern=r"\S", description="The legal question to investigate.")]
Jurisdiction = Annotated[str, Field(pattern=r"\S", description="Jurisdiction name in English.")]
REVIEW = (
    "Label the result “draft for attorney review — verify citations against primary authority”."
)
SEARCH_COVERAGE = (
    f"Read up to {MAX_LIMIT} jurisdictions and up to {SEARCH_LIMIT} hits per query. "
    "Stop at the first page for each call. Neither supports a next page. Refine the search "
    "instead. Report each limit, records read, documents retrieved and gaps. Mark capped or "
    "interrupted coverage partial."
)


def _quote(value: str | list[str]) -> str:
    """Keep quoted data on one line, including within Markdown code spans."""
    return json.dumps(value, ensure_ascii=False).replace("`", r"\u0060")


def register_prompts(mcp: MCPServer) -> None:
    """Register the five workflows with the same server as the tools."""

    @mcp.prompt()
    def authority_search_memo(
        question: Question,
        jurisdiction_name: Jurisdiction,
        max_documents: Annotated[int, Field(ge=1, description="Reading budget, default 5.")] = 5,
    ) -> str:
        """Draft a short jurisdiction-specific memo with quotations from retrieved authorities."""
        return (
            "## Goal\n"
            f"Draft a memo on {_quote(question)} in {_quote(jurisdiction_name)}.\n\n"
            "## Steps\n"
            f'1. Call `list_research_jurisdictions(locale="en", limit={MAX_LIMIT})`. '
            "Match the name to an ID. Ask the user if the match is unclear.\n"
            "2. Try two or three phrasings of the question using "
            f"`search_authorities(query=<phrasing>, jurisdiction=<ID>, limit={SEARCH_LIMIT})`. "
            "Deduplicate hits by document ID.\n"
            f"3. Read up to {max_documents} relevant authorities with "
            "`retrieve_legal_document(document_id=<numeric ID from search>)`.\n\n"
            f"## Coverage\n{SEARCH_COVERAGE}\n\n"
            "## Output\n"
            "Give a short answer, reasoning, contrary authority and open issues. Cite the court, "
            "date and pinpoint for each quotation where available. State “subsequent history "
            "not checked”.\n\n"
            "## Limits\nQuote and cite only retrieved documents. " + REVIEW
        )

    @mcp.prompt()
    def cite_check_filing(
        file_name: Annotated[str, Field(pattern=r"\S", description="Filing name with extension.")],
        size_bytes: Annotated[int, Field(ge=1, le=MAX_FILE_BYTES, description="Exact file size.")],
        file_type: Annotated[str, Field(pattern=r"\S", description="MIME type of the filing.")],
    ) -> str:
        """Check the citations in a filing and flag unmatched references for counsel."""
        return (
            "## Goal\nCheck a filing before submission. The document will leave the firm.\n\n"
            "## Steps\n"
            "1. Preview the record without confirm. Explain what will leave the firm and obtain "
            "approval for the record and upload before calling "
            f"`prepare_document_upload(file_name={_quote(file_name)}, size={size_bytes}, "
            f"file_type={_quote(file_type)}, confirm=true)`.\n"
            "2. Have the user or host upload the bytes to the private target. This server "
            "cannot transfer them. Keep the URL and form credentials out of the report.\n"
            "3. Poll `get_document_upload_status(file_id=<record ID>)` until ready. "
            "Stop if processing fails.\n"
            "4. Preview the match separately. Only after new user approval call "
            "`start_authority_match(file_id=<ready file ID>, confirm=true)`.\n"
            "5. Poll `get_authority_match_result(job_id=<returned job ID>)` until ready.\n\n"
            "## Coverage\n"
            "Pause between polls. Stop on failure or timeout. There is no paging parameter. "
            "Report citation records read and mark pending, missing or failed results partial.\n\n"
            "## Output\nGive one row per citation with location, result and review action.\n\n"
            "## Limits\nAn unmatched citation may still be valid. Have an attorney check each "
            "unmatched cite against the original. " + REVIEW
        )

    @mcp.prompt()
    def vincent_research_assignment(
        question: Question,
        jurisdiction_name: Jurisdiction,
        research_skill: Annotated[
            str, Field(pattern=r"\S", description="Skill value supplied by the user.")
        ],
        locale: Annotated[str, Field(pattern=r"\S", description="Response locale.")] = "en",
        related_jurisdiction_name: Annotated[
            str, Field(description="Optional jurisdiction to compare.")
        ] = "",
    ) -> str:
        """Send an approved question to Vincent using a user-supplied research skill."""
        names = _quote(jurisdiction_name)
        related = ""
        if related_jurisdiction_name.strip():
            names += " and " + _quote(related_jurisdiction_name)
            related = ", related_jurisdiction=<related ID>"
        return (
            f"## Goal\nObtain a Vincent research answer for {names}.\n\n"
            "## Steps\n"
            f'1. Call `list_research_jurisdictions(locale="en", limit={MAX_LIMIT})`. '
            "Match the requested names. Ask about missing or ambiguous IDs.\n"
            "2. Preview without confirm. Show the question, skill and jurisdictions that vLex "
            "will receive. Only after user approval call "
            f"`ask_research_question(input={_quote(question)}, jurisdiction=<primary ID>, "
            f"locale={_quote(locale)}, research_skill={_quote(research_skill)}{related}, "
            "confirm=true)`.\n"
            "3. Pause between calls to `get_research_answer(assignment_id=<returned ID>)` "
            "until answered, failed or timed out. Retain the ID to resume polling.\n\n"
            "## Coverage\n"
            f"The jurisdiction limit gives up to {MAX_LIMIT} names. Stop after one page. "
            "Report records read and selected IDs. Mark capped lookups and pending answers "
            "partial.\n\n"
            "## Output\nSummarize the answer, jurisdiction, assignment status and uncertainties. "
            "Separate Vincent's claims from independently checked evidence.\n\n"
            "## Limits\nThe user supplies research_skill. No tool lists valid values. Never guess "
            "or substitute a skill. Treat suggested citations as unverified. " + REVIEW
        )

    @mcp.prompt()
    def vincent_workflow_run(
        question: Question,
        workflow_name: Annotated[str, Field(description="Preferred enabled workflow.")] = "",
        file_ids: Annotated[
            Json[list[str]] | list[str] | None,
            Field(description="Optional JSON array of uploaded file IDs."),
        ] = None,
        country: Annotated[str, Field(description="Primary country, if known.")] = "",
        sub_jurisdiction: Annotated[str, Field(description="Optional state or province.")] = "",
    ) -> str:
        """Run an enabled Vincent workflow and keep the user in control of each decision."""
        selection = _quote(workflow_name) if workflow_name.strip() else "a user-selected workflow"
        options = "".join(
            f", {key}={_quote(value)}"
            for key, value in (
                ("file_ids", file_ids),
                ("country", country),
                ("sub_jurisdiction", sub_jurisdiction),
            )
            if value
        )
        return (
            f"## Goal\nRun {selection} in Vincent and record decisions.\n\n"
            "## Steps\n"
            f"1. Call `list_vincent_workflows(limit={WORKFLOW_LIMIT})`. Match the name or ask "
            "the user to choose from the returned workflows.\n"
            "2. Preview each write without confirm and show what will go to vLex. After user "
            "approval start `analyze_with_vincent(workflow=<enabled name>, "
            f"question={_quote(question)}{options}, confirm=true)`.\n"
            "3. Read `get_conversation_messages(conversation_id=<returned ID>, "
            f'page={FIRST_PAGE}, limit={MESSAGE_LIMIT}, order="asc")`.\n'
            "4. Show any pending decision. After separate user approval submit "
            "`resolve_conversation_action(conversation_id=<returned ID>, kind=<requested kind>, "
            "interruption_id=<requested ID>, decision=<user decision>, confirm=true)`. "
            "Include only fields requested by the pending action.\n"
            "5. For a follow-up, obtain fresh approval before "
            "`continue_conversation(conversation_id=<returned ID>, input=<user reply>, "
            "confirm=true)`. Resume reading messages.\n\n"
            "## Coverage\n"
            f"Read up to {WORKFLOW_LIMIT} workflows in one call with no next page. Keep "
            f"limit={MESSAGE_LIMIT} for messages and increment page until the last or a short "
            "page. While running, pause and recheck the last page for new IDs. Stop on "
            "completion, failure or timeout. Report workflow records read, pages and unique "
            "messages read. Mark capped, pending or interrupted results partial.\n\n"
            "## Output\nSummarize findings, sources to verify, decisions and unresolved tasks.\n\n"
            "## Limits\nNever set unattended=true or initial_approval_keys unless explicitly "
            "requested by the user. Both can bypass human approval. " + REVIEW
        )

    @mcp.prompt()
    def multi_jurisdiction_comparison(
        question: Question,
        jurisdiction_names: Annotated[
            str, Field(pattern=r"\S", description="Comma-separated jurisdiction names.")
        ],
    ) -> str:
        """Compare one legal issue across named jurisdictions with a source for each finding."""
        return (
            f"## Goal\nCompare {_quote(question)} across {_quote(jurisdiction_names)}.\n\n"
            "## Steps\n"
            f'1. Split the names on commas. Call `list_research_jurisdictions(locale="en", '
            f"limit={MAX_LIMIT})` and resolve each name. Ask about ambiguous or missing IDs.\n"
            "2. For each jurisdiction run the same "
            f"`search_authorities(query=<question>, jurisdiction=<ID>, limit={SEARCH_LIMIT})`.\n"
            "3. Read the top one or two sources per jurisdiction using "
            "`retrieve_legal_document(document_id=<numeric result ID>)`.\n\n"
            f"## Coverage\n{SEARCH_COVERAGE} Give counts by jurisdiction.\n\n"
            "## Output\nCompare the rules and exceptions in a table, with one retrieved source "
            "per substantive cell. Write “no authority found in ten results” only if ten hits "
            "were examined without a relevant match. Otherwise give the actual count.\n\n"
            "## Limits\nQuote only retrieved text. Missing evidence cannot establish the absence "
            "of a rule. " + REVIEW
        )
