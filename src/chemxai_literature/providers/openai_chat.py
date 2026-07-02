from __future__ import annotations

from typing import TypeVar

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel

SchemaT = TypeVar("SchemaT", bound=BaseModel)


class OpenAIChatProvider:
    """LangChain-backed provider with Pydantic structured output."""

    def __init__(
        self,
        api_key: str,
        default_model: str,
        *,
        base_url: str | None = None,
        structured_output_method: str = "json_schema",
    ):
        self.api_key = api_key
        self.default_model = default_model
        self.base_url = base_url
        self.structured_output_method = structured_output_method

    async def extract(
        self,
        *,
        schema: type[SchemaT],
        system_prompt: str,
        user_prompt: str,
        model: str | None = None,
    ) -> tuple[SchemaT, str]:
        chat = ChatOpenAI(
            openai_api_key=self.api_key,
            model=model or self.default_model,
            openai_api_base=self.base_url,
            temperature=0,
            max_retries=2,
        )
        structured = chat.with_structured_output(
            schema,
            method=self.structured_output_method,
            include_raw=True,
        )
        result = await structured.ainvoke(
            [
                SystemMessage(content=system_prompt),
                HumanMessage(content=user_prompt),
            ]
        )

        parsing_error = result.get("parsing_error")
        if parsing_error is not None:
            raise ValueError(f"Structured-output parsing failed: {parsing_error}")

        parsed = result.get("parsed")
        if parsed is None:
            raise ValueError("The model returned no parsed structured output.")

        raw = result.get("raw")
        raw_content = getattr(raw, "content", "")
        return parsed, str(raw_content)
