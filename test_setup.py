"""
Quick setup verification script for File Organizer.
Run this to check if all dependencies are properly installed.
"""
import sys


def test_imports():
    """Test if all required packages can be imported."""
    print("Testing Python package imports...")
    errors = []

    packages = [
        ('flask', 'Flask'),
        ('flask_cors', 'Flask-CORS'),
        ('openai', 'OpenAI'),
        ('PyPDF2', 'PyPDF2'),
        ('PIL', 'Pillow'),
        ('pytesseract', 'pytesseract'),
        ('dotenv', 'python-dotenv')
    ]

    for module, name in packages:
        try:
            __import__(module)
            print(f"  ✓ {name}")
        except ImportError as e:
            print(f"  ✗ {name} - {str(e)}")
            errors.append(name)

    return errors


def test_tesseract():
    """Test if Tesseract OCR is installed and accessible."""
    print("\nTesting Tesseract OCR...")
    try:
        import pytesseract
        from PIL import Image
        import io

        # Try to get Tesseract version
        version = pytesseract.get_tesseract_version()
        print(f"  ✓ Tesseract OCR is installed (version {version})")
        return True
    except Exception as e:
        print(f"  ✗ Tesseract OCR not found or not accessible")
        print(f"    Error: {str(e)}")
        print("    Please install Tesseract OCR:")
        print("    - Ubuntu/Debian: sudo apt-get install tesseract-ocr")
        print("    - macOS: brew install tesseract")
        print("    - Windows: https://github.com/UB-Mannheim/tesseract/wiki")
        return False


def test_env_file():
    """Test if .env file exists and has OpenAI API key."""
    print("\nTesting environment configuration...")
    import os
    from pathlib import Path

    env_file = Path('.env')
    if not env_file.exists():
        print("  ✗ .env file not found")
        print("    Please copy .env.example to .env and add your OpenAI API key")
        return False

    from dotenv import load_dotenv
    load_dotenv()

    api_key = os.getenv('OPENAI_API_KEY')
    if not api_key:
        print("  ✗ OPENAI_API_KEY not set in .env file")
        print("    Please add your OpenAI API key to the .env file")
        return False

    if api_key == 'your_openai_api_key_here':
        print("  ✗ OPENAI_API_KEY is still using the placeholder value")
        print("    Please replace it with your actual OpenAI API key")
        return False

    print(f"  ✓ .env file exists and API key is set")
    print(f"    Key starts with: {api_key[:10]}...")
    return True


def test_modules():
    """Test if local modules can be imported."""
    print("\nTesting local modules...")
    errors = []

    modules = [
        'file_processor',
        'ai_analyzer',
        'file_organizer',
        'app'
    ]

    for module in modules:
        try:
            __import__(module)
            print(f"  ✓ {module}.py")
        except Exception as e:
            print(f"  ✗ {module}.py - {str(e)}")
            errors.append(module)

    return errors


def main():
    """Run all tests."""
    print("=" * 60)
    print("File Organizer - Setup Verification")
    print("=" * 60)

    all_good = True

    # Test package imports
    import_errors = test_imports()
    if import_errors:
        all_good = False
        print(f"\n⚠ Missing packages: {', '.join(import_errors)}")
        print("Run: pip install -r requirements.txt")

    # Test Tesseract
    if not test_tesseract():
        all_good = False

    # Test environment file
    if not test_env_file():
        all_good = False

    # Test local modules
    module_errors = test_modules()
    if module_errors:
        all_good = False

    # Summary
    print("\n" + "=" * 60)
    if all_good:
        print("✓ All checks passed! Your setup is ready.")
        print("\nTo start the application, run:")
        print("  python app.py")
        print("\nThen open your browser to: http://localhost:5000")
    else:
        print("✗ Some checks failed. Please fix the issues above.")
        sys.exit(1)
    print("=" * 60)


if __name__ == '__main__':
    main()
