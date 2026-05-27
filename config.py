import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from rich.console import Console

# Use rich console for premium styling and color logging
console = Console()

# Resolve the workspace directory and load the environment variables from .env
BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / ".env"

def load_and_validate_config() -> str:
    """
    Loads environment variables from .env and retrieves/validates the Gemini API Key.
    If the key is missing, provides clean, step-by-step instructions to the user.
    """
    # Load .env file if it exists
    if ENV_PATH.exists():
        load_dotenv(dotenv_path=ENV_PATH)
    else:
        load_dotenv()  # Fallback to standard environment loading
        
    api_key = os.getenv("GEMINI_API_KEY")
    
    if not api_key or api_key == "your_gemini_api_key_here":
        console.print("\n[bold red]Configuration Error:[/bold red] Gemini API Key is missing!", style="red")
        console.print("\n[bold cyan]Please follow these quick steps to set it up:[/bold cyan]")
        console.print("  1. In this project folder, create a file named [green].env[/green].")
        console.print("  2. Add the following line to the [green].env[/green] file:")
        console.print("     [bold yellow]GEMINI_API_KEY=your_actual_api_key_here[/bold yellow]")
        console.print("  3. Save the file and restart the application.")
        console.print("\n[dim]Note: You can get an API key from Google AI Studio.[/dim]\n")
        sys.exit(1)
        
    return api_key

# Load configuration so other modules can import the validated key
GEMINI_API_KEY = load_and_validate_config()
