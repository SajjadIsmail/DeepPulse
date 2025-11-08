#!/usr/bin/env python3
"""
Quick Setup Script for Deep Research AI Agent
Automates the initial setup process for new contributors
"""

import os
import sys
import subprocess
from pathlib import Path


def print_header(text):
    """Print a formatted header"""
    print("\n" + "=" * 70)
    print(f"  {text}")
    print("=" * 70 + "\n")


def check_python_version():
    """Check if Python version is compatible"""
    print_header("Checking Python Version")
    
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 10):
        print(f"❌ Python 3.10+ required. You have Python {version.major}.{version.minor}")
        sys.exit(1)
    
    print(f"✅ Python {version.major}.{version.minor}.{version.micro} detected")


def setup_virtual_environment():
    """Create and activate virtual environment"""
    print_header("Setting Up Virtual Environment")
    
    venv_path = Path("venv")
    
    if venv_path.exists():
        print("⚠️  Virtual environment already exists")
        response = input("Do you want to recreate it? (y/N): ")
        if response.lower() != 'y':
            print("✅ Using existing virtual environment")
            return
        print("🗑️  Removing old virtual environment...")
        import shutil
        shutil.rmtree(venv_path)
    
    print("📦 Creating virtual environment...")
    subprocess.run([sys.executable, "-m", "venv", "venv"], check=True)
    print("✅ Virtual environment created")


def install_dependencies():
    """Install project dependencies"""
    print_header("Installing Dependencies")
    
    # Determine pip path
    if sys.platform == "win32":
        pip_path = Path("venv/Scripts/pip.exe")
        python_path = Path("venv/Scripts/python.exe")
    else:
        pip_path = Path("venv/bin/pip")
        python_path = Path("venv/bin/python")
    
    if not pip_path.exists():
        print("❌ Virtual environment not found. Run setup again.")
        sys.exit(1)
    
    print("📥 Installing requirements...")
    subprocess.run([str(pip_path), "install", "-r", "requirements.txt"], check=True)
    print("✅ Dependencies installed")
    
    # Install spaCy model
    print("\n📥 Downloading spaCy language model...")
    subprocess.run([str(python_path), "-m", "spacy", "download", "en_core_web_sm"], check=True)
    print("✅ spaCy model installed")


def setup_environment_file():
    """Create .env file from template"""
    print_header("Setting Up Environment File")
    
    env_file = Path(".env")
    env_example = Path(".env.example")
    
    if env_file.exists():
        print("⚠️  .env file already exists")
        response = input("Do you want to overwrite it? (y/N): ")
        if response.lower() != 'y':
            print("✅ Using existing .env file")
            return
    
    if not env_example.exists():
        print("❌ .env.example file not found")
        sys.exit(1)
    
    # Copy template
    with open(env_example, 'r') as src:
        content = src.read()
    
    with open(env_file, 'w') as dst:
        dst.write(content)
    
    print("✅ .env file created from template")
    print("\n⚠️  IMPORTANT: Edit .env file and add your API keys:")
    print("   - GOOGLE_API_KEY (required)")
    print("   - TAVILY_API_KEY (required)")
    print("   - PERPLEXITY_API_KEY (optional)")


def create_data_directory():
    """Create data directory for database"""
    print_header("Creating Data Directory")
    
    data_dir = Path("data")
    data_dir.mkdir(exist_ok=True)
    print("✅ Data directory created")


def run_tests():
    """Run test suite to verify setup"""
    print_header("Running Tests (Optional)")
    
    response = input("Do you want to run tests to verify setup? (y/N): ")
    if response.lower() != 'y':
        print("⏭️  Skipping tests")
        return
    
    # Determine python path
    if sys.platform == "win32":
        python_path = Path("venv/Scripts/python.exe")
    else:
        python_path = Path("venv/bin/python")
    
    print("\n🧪 Running test suite...")
    result = subprocess.run(
        [str(python_path), "-m", "pytest", "tests/", "-v"],
        capture_output=False
    )
    
    if result.returncode == 0:
        print("✅ All tests passed")
    else:
        print("⚠️  Some tests failed. This may be due to missing API keys.")


def display_next_steps():
    """Display next steps for user"""
    print_header("Setup Complete! 🎉")
    
    print("Next steps:")
    print("\n1. Edit .env file with your API keys:")
    print("   - Get Google API key: https://makersuite.google.com/app/apikey")
    print("   - Get Tavily API key: https://tavily.com/")
    print("   - Get Perplexity API key (optional): https://www.perplexity.ai/settings/api")
    
    print("\n2. Activate the virtual environment:")
    if sys.platform == "win32":
        print("   .\\venv\\Scripts\\Activate.ps1")
    else:
        print("   source venv/bin/activate")
    
    print("\n3. Run the application:")
    print("   streamlit run app.py")
    
    print("\n4. Or run the API server:")
    print("   uvicorn api.main:app --reload")
    
    print("\n📚 Documentation:")
    print("   - README.md - Project overview")
    print("   - CONTRIBUTING.md - Contribution guidelines")
    print("   - docs/ - Detailed documentation")
    
    print("\n🐛 Issues or questions?")
    print("   - Check docs/COMPLETE_DOCUMENTATION.md")
    print("   - Create an issue on GitHub")
    
    print("\n" + "=" * 70)


def main():
    """Main setup function"""
    print("\n" + "🔍" * 20)
    print("  DEEP RESEARCH AI AGENT - SETUP SCRIPT")
    print("🔍" * 20)
    
    try:
        check_python_version()
        setup_virtual_environment()
        install_dependencies()
        setup_environment_file()
        create_data_directory()
        run_tests()
        display_next_steps()
        
    except subprocess.CalledProcessError as e:
        print(f"\n❌ Setup failed: {e}")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n\n⚠️  Setup cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
