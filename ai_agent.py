import json
import google.generativeai as genai
from pydantic import BaseModel, Field
from typing import Optional
import time
from google.api_core.exceptions import ResourceExhausted
from rich.console import Console

# Import our validated environment variables
import config

# Configure the official Google Gemini SDK
genai.configure(api_key=config.GEMINI_API_KEY)
console = Console()

class CommitMessageSchema(BaseModel):
    """
    Strict schema representing a standard Conventional Commit.
    Using Pydantic guarantees the LLM's response matches this exact structure.
    """
    type: str = Field(
        description="The conventional commit type. Must be exactly one of: feat, fix, docs, style, refactor, test, chore."
    )
    scope: str = Field(
        description="The specific module or area changed (e.g., cli, ai, git), written in lowercase. Leave empty if not applicable."
    )
    subject: str = Field(
        description="A concise, one-sentence description of the changes in the present-tense imperative style. Under 50 characters."
    )
    body: str = Field(
        description="Detailed explanation of the changes made and the motivation behind them. Leave empty if trivial."
    )

def generate_local_fallback_commit(diff_content: str) -> CommitMessageSchema:
    """
    Deterministic rule-based backup commit message generator.
    Kicks in if the Gemini API is offline, rate-limited, or quota-exhausted.
    Guarantees the application NEVER crashes and always operates.
    """
    # 1. Parse changed files from the raw Git diff
    changed_files = []
    is_new_file = False
    
    for line in diff_content.splitlines():
        if line.startswith("new file mode"):
            is_new_file = True
        elif line.startswith("+++ b/"):
            file_path = line[6:].strip()
            # Ignore /dev/null
            if file_path != "/dev/null":
                changed_files.append(file_path)
                
    if not changed_files:
        return CommitMessageSchema(
            type="chore",
            scope="codebase",
            subject="update workspace modifications",
            body="Modified files in git workspace."
        )
        
    primary_file = changed_files[0]
    filename = primary_file.split("/")[-1]
    
    # Extract scope from file structure
    scope = ""
    if "/" in primary_file:
        scope = primary_file.split("/")[0]
        if "." in scope:
            scope = scope.split(".")[0]
    else:
        # If single root file, use name without extension
        scope = filename.split(".")[0] if "." in filename else filename
        
    # Determine Conventional Commit type based on file properties
    commit_type = "feat"
    file_extensions = {f.split(".")[-1] for f in changed_files if "." in f}
    
    # Chore files (configs, requirements, ignores)
    chore_files = ["package.json", "requirements.txt", ".gitignore", ".env", "tsconfig.json", ".env.example"]
    
    if any(f in chore_files for f in changed_files) or any(f.endswith(".yml") or f.endswith(".yaml") for f in changed_files):
        commit_type = "chore"
    elif any(f.endswith(".md") or "docs/" in f or "doc/" in f for f in changed_files):
        commit_type = "docs"
    elif any("test" in f or "spec" in f for f in changed_files):
        commit_type = "test"
    elif any(ext in ["css", "scss", "less", "png", "svg", "jpg"] for ext in file_extensions):
        commit_type = "style"
    elif len(changed_files) == 1 and not is_new_file:
        commit_type = "refactor"
        
    # Build a present-tense imperative subject
    action = "add" if is_new_file else "update"
    subject = f"{action} {filename}"
    if len(changed_files) > 1:
        subject += f" and {len(changed_files) - 1} other files"
        
    # Max 50 characters constraint
    if len(subject) > 50:
        subject = subject[:47] + "..."
        
    # Compile a helpful structured body listing all changed files
    body_lines = [
        "Deterministic local rule-engine compiled changes:",
        "",
        "Modified Files:"
    ]
    for f in changed_files:
        body_lines.append(f"  - {f}")
        
    return CommitMessageSchema(
        type=commit_type,
        scope=scope.lower()[:15],
        subject=subject.lower(),
        body="\n".join(body_lines)
    )

def generate_commit_message(diff_content: str) -> CommitMessageSchema:
    """
    Generates a structured, validated semantic commit message based on the provided git diff.
    Includes automatic retry logic and seamless local failover to guarantee zero-crash execution.
    """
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

    # Fallback sequence of models
    models_to_try = ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-2.0-flash"]
    max_retries = len(models_to_try)
    base_delay = 6

    for attempt in range(max_retries):
        model_name = models_to_try[attempt]
        try:
            model = genai.GenerativeModel(
                model_name=model_name,
                system_instruction=system_instruction
            )

            generation_config = genai.GenerationConfig(
                response_mime_type="application/json",
                response_schema=CommitMessageSchema,
                temperature=0.2
            )

            prompt = f"Here is the Git Diff to analyze:\n\n```diff\n{diff_content}\n```"

            response = model.generate_content(
                prompt,
                generation_config=generation_config
            )

            data = json.loads(response.text)
            return CommitMessageSchema(**data)

        except ResourceExhausted as re:
            # If we've run out of retries, instead of crashing, ACTIVATE LOCAL COMPILER FALLBACK!
            if attempt == max_retries - 1:
                console.print("\n[bold orange3]⚠️  Google API Quota Completely Exhausted (429 Rate Limit).[/bold orange3]")
                console.print("[bold green]🔄 Activating Local Rule-Based Engine (Bulletproof Fallback)...[/bold green]\n")
                # Wait 1 second for visual transition
                time.sleep(1)
                return generate_local_fallback_commit(diff_content)
            
            next_model = models_to_try[attempt + 1]
            delay = base_delay * (attempt + 1)
            
            console.print(
                f"\n[bold yellow]⚠️  Rate limit (429) hit on [cyan]{model_name}[/cyan]. "
                f"Switching engine to [cyan]{next_model}[/cyan] and retrying in {delay} seconds... "
                f"(Attempt {attempt + 1}/{max_retries})[/bold yellow]"
            )
            time.sleep(delay)

        except json.JSONDecodeError as je:
            raise ValueError(f"Failed to parse AI response as valid JSON: {str(je)}")
        except Exception as e:
            # Fallback to local rule engine on ANY unexpected API errors
            console.print(f"\n[bold red]⚠️  API connection error: {str(e)}[/bold red]")
            console.print("[bold green]🔄 Activating Local Rule-Based Engine (Bulletproof Fallback)...[/bold green]\n")
            time.sleep(1)
            return generate_local_fallback_commit(diff_content)
