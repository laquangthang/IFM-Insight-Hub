"""
Helper script to add HuggingFace token to .env file
"""

import os
import sys
from pathlib import Path

# Configure stdout for UTF-8
if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except:
        pass

def add_huggingface_token(token: str):
    """Add or update HUGGINGFACE_TOKEN in .env file"""
    env_path = Path(__file__).parent / ".env"
    
    # Read existing .env if it exists
    env_vars = {}
    if env_path.exists():
        with open(env_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    env_vars[key.strip()] = value.strip()
    
    # Add or update HUGGINGFACE_TOKEN
    env_vars['HUGGINGFACE_TOKEN'] = token
    
    # Write back to .env
    with open(env_path, 'w', encoding='utf-8') as f:
        for key, value in env_vars.items():
            f.write(f"{key}={value}\n")
    
    print(f"[OK] HUGGINGFACE_TOKEN has been added to {env_path}")
    print(f"     Token: {token[:20]}...{token[-10:]}")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        token = sys.argv[1]
    else:
        token = input("Enter your HuggingFace token: ").strip()
        if not token:
            print("[ERROR] Token is required!")
            sys.exit(1)
    
    add_huggingface_token(token)
    print("\n[OK] Setup complete! You can now use Pyannote.audio for acoustic diarization.")

