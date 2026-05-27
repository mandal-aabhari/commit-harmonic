import json
import google.generativeai as genai
from pydantic import BaseModel, Field
from typing import Optional

# Import our validated environment variables
import config

# Configure the official Google Gemini SDK
genai.configure(api_key=config.GEMINI_API_KEY)

class CommitMessageSchema(BaseModel):
    """
    Strict schema representing a standard Conventional Commit.
    Using Pydantic guarantees the LLM's response matches this exact structure.
    """
    type: str = Field(
        description="The conventional commit type. Must be exactly one of: feat (new feature), fix (bug fix), docs (documentation changes), style (formatting, white-space), refactor (code change that neither fixes a bug nor adds a feature), test (adding missing tests), chore (updating build tasks, package manager configs etc.)."
    )
    scope: str = Field(
        description="The specific module or area changed (e.g., cli, ai, git), written in lowercase. Leave empty if the change is global or doesn't fit a specific scope."
    )
    subject: str = Field(
        description="A concise, one-sentence description of the changes in the present-tense imperative style (e.g., 'add configuration loader' instead of 'added config loaders'). Written in lowercase, without a trailing period. Maximum 50 characters."
    )
    body: str = Field(
        description="Detailed explanation of the changes made and the motivation behind them. Why was this done, what was the problem, and how was it solved? Use bullet points if helpful. Leave empty if the change is self-explanatory."
    )

def generate_commit_message(diff_content: str) -> CommitMessageSchema:
    """
    Generates a structured, validated semantic commit message based on the provided git diff.
    """
    # Instruct the model on its role, constraints, and standard Conventional Commit guidelines
    system_instruction = (
        "You are an expert software engineer and a master of Git version control.\n"
        "Your task is to analyze the provided git diff and generate a perfectly structured "
        "Conventional Commit message in JSON format that strictly adheres to the schema provided.\n\n"
        "Guidelines:\n"
        "- Analyze the diff thoroughly to identify the primary intent of the changes.\n"
        "- Select the correct conventional type (feat, fix, docs, refactor, style, test, chore).\n"
        "- Keep the subject present-tense, imperative, and under 50 characters.\n"
        "- Provide a helpful detailed explanation in the body of why this change was made and what it does. "
        "If the change is extremely trivial, the body can be left empty.\n"
        "- Ensure the output is strictly valid JSON conforming to the requested schema. No markdown formatting."
    )

    try:
        # Initialize Gemini model. Gemini 2.5 Flash is highly capable and extremely fast.
        model = genai.GenerativeModel(
            model_name="gemini-2.5-flash",
            system_instruction=system_instruction
        )

        # Force the model to output structured JSON matching our Pydantic model
        generation_config = genai.GenerationConfig(
            response_mime_type="application/json",
            response_schema=CommitMessageSchema,
            temperature=0.2  # Low temperature for deterministic, highly structured behavior
        )

        prompt = f"Here is the Git Diff to analyze:\n\n```diff\n{diff_content}\n```"

        response = model.generate_content(
            prompt,
            generation_config=generation_config
        )

        # Parse the JSON response directly into our Pydantic object
        # Since response_schema is passed, Gemini is guaranteed to output valid JSON matching the schema.
        data = json.loads(response.text)
        return CommitMessageSchema(**data)

    except json.JSONDecodeError as je:
        raise ValueError(f"Failed to parse AI response as valid JSON: {str(je)}")
    except Exception as e:
        raise RuntimeError(f"Error communicating with Gemini AI: {str(e)}")
