import sys
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.align import Align
import questionary

# Import our custom modules
import git_utils
import ai_agent

# Initialize rich console for terminal visuals
console = Console()

def print_banner() -> None:
    """Prints a beautiful, modern terminal banner for CommitHarmonic."""
    banner = (
        "  _  _                                    _      \n"
        " | || | __ _  _ _  _ __   ___  _ _   _ _  (_) __ \n"
        " | __ |/ _` || '_|| '  \\ / _ \\| ' \\ | ' \\ | |/ _|\n"
        " |_||_|\\__,_||_|  |_|_|_|\\___/|_||_||_||_||_|\\__|\n"
    )
    console.print(Panel(
        Align.center(f"[bold cyan]{banner}[/bold cyan]\n[italic dim]Compose elegant, semantic commits with AI - Your Agentic Conductor[/italic dim]"),
        border_style="cyan",
        title="CommitHarmonic v1.0 🎶"
    ))

def format_commit_string(commit_data: ai_agent.CommitMessageSchema) -> str:
    """Formats the structured CommitMessageSchema into a standard conventional commit string."""
    scope_str = f"({commit_data.scope})" if commit_data.scope.strip() else ""
    header = f"{commit_data.type}{scope_str}: {commit_data.subject}"
    
    if commit_data.body.strip():
        return f"{header}\n\n{commit_data.body}"
    return header

def display_proposed_commit(commit_data: ai_agent.CommitMessageSchema) -> None:
    """Renders the proposed commit message inside a stunning, color-coded terminal dashboard."""
    # Color-code based on conventional commit type
    type_colors = {
        "feat": "green",
        "fix": "red",
        "docs": "yellow",
        "style": "magenta",
        "refactor": "blue",
        "test": "cyan",
        "chore": "bright_black"
    }
    header_color = type_colors.get(commit_data.type, "white")
    
    scope_display = f" ({commit_data.scope})" if commit_data.scope.strip() else ""
    
    # Construct stylized Rich text
    msg_text = Text()
    msg_text.append("HEADER:  ", style="bold dim")
    msg_text.append(commit_data.type, style=f"bold {header_color}")
    msg_text.append(scope_display, style="bold cyan")
    msg_text.append(f": {commit_data.subject}\n", style="bold white")
    
    if commit_data.body.strip():
        msg_text.append("\nBODY:\n", style="bold dim")
        # Indent body for clean reading
        indented_body = "\n".join(f"  {line}" for line in commit_data.body.strip().split("\n"))
        msg_text.append(indented_body, style="italic green")
        
    console.print("\n")
    console.print(Panel(
        msg_text,
        title="[bold green]Proposed Commit Message[/bold green]",
        border_style="green",
        expand=False
    ))

def edit_commit_interactively(commit_data: ai_agent.CommitMessageSchema) -> ai_agent.CommitMessageSchema:
    """Allows the user to manually edit the generated commit details in the terminal."""
    console.print("\n[bold yellow]Editing commit message components:[/bold yellow]")
    
    new_type = questionary.select(
        "Select commit type:",
        choices=["feat", "fix", "docs", "style", "refactor", "test", "chore"],
        default=commit_data.type
    ).ask()
    
    new_scope = questionary.text(
        "Enter scope (optional):",
        default=commit_data.scope
    ).ask()
    
    new_subject = questionary.text(
        "Enter subject (max 50 chars, imperative):",
        default=commit_data.subject
    ).ask()
    
    new_body = questionary.text(
        "Enter body detailed explanation (optional, press Enter for none):",
        default=commit_data.body
    ).ask()
    
    return ai_agent.CommitMessageSchema(
        type=new_type or "chore",
        scope=new_scope or "",
        subject=new_subject or "update codebase",
        body=new_body or ""
    )

def main() -> None:
    print_banner()
    
    # 1. Verify Git setup
    if not git_utils.is_git_repository():
        console.print("[bold red]Error:[/bold red] This directory is not a Git repository. Run [cyan]git init[/cyan] first!", style="red")
        sys.exit(1)
        
    # 2. Check staged/unstaged changes
    try:
        if not git_utils.has_staged_changes():
            if git_utils.has_unstaged_changes() or git_utils.has_untracked_files():
                console.print("[yellow]Notice:[/yellow] You have changes in your workspace, but none are staged yet.")
                stage_all = questionary.confirm(
                    "Would you like to stage ALL current changes (git add -A) now?",
                    default=True
                ).ask()
                
                if stage_all:
                    with console.status("[bold green]Staging all changes...[/bold green]"):
                        git_utils.stage_all_changes()
                    console.print("[bold green]✓[/bold green] All changes successfully staged.")
                else:
                    console.print("[bold yellow]Exiting.[/bold yellow] Please stage your changes manually using [cyan]git add <files>[/cyan] and run me again!")
                    sys.exit(0)
            else:
                console.print("[bold green]✓ Your workspace is completely clean.[/bold green] Nothing to commit!")
                sys.exit(0)
                
        # 3. Retrieve staged diff
        with console.status("[bold green]Reading staged Git diff...[/bold green]"):
            diff = git_utils.get_staged_diff()
            
        if not diff.strip():
            console.print("[bold red]Error:[/bold red] Staged diff is empty. Cannot generate commit message.")
            sys.exit(1)
            
        # 4. Generate structured commit message using Gemini
        commit_message_obj = None
        while True:
            with console.status("[bold green]Composing semantic commit message with Gemini AI...[/bold green]", spinner="arc"):
                commit_message_obj = ai_agent.generate_commit_message(diff)
                
            display_proposed_commit(commit_message_obj)
            
            # 5. Prompt user for action
            action = questionary.select(
                "What would you like to do?",
                choices=[
                    "🚀 Execute Commit",
                    "✏️  Edit Message Components",
                    "🔄 Regenerate Message (AI)",
                    "❌ Cancel & Exit"
                ]
            ).ask()
            
            if action == "🚀 Execute Commit":
                final_message = format_commit_string(commit_message_obj)
                with console.status("[bold green]Executing git commit...[/bold green]"):
                    commit_output = git_utils.commit_changes(final_message)
                
                console.print("\n")
                console.print(Panel(
                    Text(commit_output, style="green"),
                    title="[bold green]Git Commit Successful! 🚀[/bold green]",
                    border_style="green",
                    expand=False
                ))
                break
                
            elif action == "✏️  Edit Message Components":
                commit_message_obj = edit_commit_interactively(commit_message_obj)
                # Redisplay and prompt again with the edited version
                continue
                
            elif action == "🔄 Regenerate Message (AI)":
                # Loops again to call API again
                console.print("[dim]Regenerating with Gemini...[/dim]")
                continue
                
            else:
                console.print("[bold yellow]Cancelled.[/bold yellow] Your staged changes remain untouched.")
                sys.exit(0)
                
    except git_utils.GitError as ge:
        console.print(f"\n[bold red]Git Operation Failed:[/bold red] {str(ge)}")
        sys.exit(1)
    except Exception as e:
        console.print(f"\n[bold red]Unexpected Application Error:[/bold red] {str(e)}")
        sys.exit(1)
    except KeyboardInterrupt:
        console.print("\n\n[bold yellow]Process interrupted by user. Exiting gracefully.[/bold yellow]")
        sys.exit(0)

if __name__ == "__main__":
    main()
