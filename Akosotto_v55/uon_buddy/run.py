"""
UON Buddy — Quick Start
========================
Run:  python run.py
  OR  Double-click install_and_run.bat  (Windows)
"""
import subprocess, sys, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))

print("="*54)
print("  AKOSOTTO — AI Study Buddy for UON")
print("  CSY2088 Group Project (AI) | 2025-26")
print("  Team: Alan Biju · Jamshad Ali Thanduparakkal Karappurath")
print("        Mohammed Badru Zhaman · Muhammad Huzaifa Shafique")
print("="*54)

# ── Step 1: Ensure Flask is installed ──────────────────
try:
    import flask
    print(f"\n✅ Flask {flask.__version__} found.")
except ImportError:
    print("\n📦 Flask not found. Installing now...")
    try:
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", "flask", "--quiet"],
            stderr=subprocess.DEVNULL
        )
        import flask
        print(f"   ✅ Flask {flask.__version__} installed.")
    except Exception as e:
        print(f"\n❌  Could not install Flask automatically.")
        print(f"    Error: {e}")
        print(f"\n    FIX: Open a terminal/command prompt and run:")
        print(f"         pip install flask openai")
        print(f"\n    Then run this file again.")
        input("\n    Press Enter to exit...")
        sys.exit(1)

# ── Step 1b: Ensure OpenAI is installed ────────────────
try:
    import openai
    print(f"✅ OpenAI {openai.__version__} found.")
except ImportError:
    print("\n📦 OpenAI package not found. Installing now...")
    try:
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", "openai>=1.0.0", "--quiet"],
            stderr=subprocess.DEVNULL
        )
        import openai
        print(f"   ✅ OpenAI {openai.__version__} installed.")
    except Exception as e:
        print(f"\n⚠️  Could not install OpenAI package automatically.")
        print(f"    Error: {e}")
        print(f"    UON Buddy will still work — GPT features will be disabled until you run:")
        print(f"         pip install openai")

# ── Step 2: OpenAI API Key setup ───────────────────────
from config import has_api_key, get_api_key, save_api_key

if has_api_key():
    key_preview = get_api_key()
    masked = key_preview[:7] + "..." + key_preview[-4:] if len(key_preview) > 11 else "***"
    print(f"\n✅ OpenAI API key found ({masked})")
    print("   GPT-powered responses: ENABLED 🤖")
else:
    print("\n" + "─"*54)
    print("  🔑  OpenAI API Key Setup")
    print("─"*54)
    print("  UON Buddy uses ChatGPT to answer open-ended questions.")
    print("  Without a key, it still works using the local database.")
    print("")
    print("  To get a key: https://platform.openai.com/api-keys")
    print("")
    key_input = input("  Paste your OpenAI API key (or press Enter to skip): ").strip()
    if key_input and key_input.startswith("sk-"):
        save_api_key(key_input)
        print("  ✅ API key saved! GPT responses enabled.")
    elif key_input:
        print("  ⚠️  That doesn't look like a valid key (should start with 'sk-').")
        print("  Continuing without GPT — you can add it to config.json later.")
    else:
        print("  ℹ️  Skipped. Running in local-only mode.")
        print("     To add later, edit config.json or set OPENAI_API_KEY environment variable.")
    print("─"*54)

# ── Step 3: Init database ──────────────────────────────
try:
    from database import init_db, init_admin_account, get_conn
    init_db()
    init_admin_account()  # Seed default admin account if none exists
except Exception as e:
    print(f"\n❌  Database error: {e}")
    input("Press Enter to exit...")
    sys.exit(1)

# ── Step 4: Seed if empty ──────────────────────────────
n_modules = 0  # initialise before try block to prevent NameError on line 114
n_users   = 0
try:
    with get_conn() as c:
        n_modules = c.execute("SELECT COUNT(*) FROM modules").fetchone()[0]
        n_users   = c.execute("SELECT COUNT(*) FROM users").fetchone()[0]

    if n_users == 0:
        print("\n🌱 First run — creating demo account...")
        from seed_data import seed; seed()
        with get_conn() as c:
            n_modules = c.execute("SELECT COUNT(*) FROM modules").fetchone()[0]
            n_users   = c.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        print(f"   ✅ {n_users} user(s) created, {n_modules} modules loaded.")
except Exception as e:
    print(f"\n❌  Seeding error: {e}")

# ── Step 5: Print credentials ─────────────────────────
print(f"\n✅ Database: {n_modules} modules · {n_users} account(s)")
print("\n   🔑 Demo Login:")
print("   ┌─────────────────────────────────────────┐")
print("   │  Student ID    Password                 │")
print("   ├─────────────────────────────────────────┤")
print("   │  DEMO001       demo1234                 │")
print("   └─────────────────────────────────────────┘")
print("   ℹ️  Students register at /register")
print("\n   🛡 Admin Login:")
print("   ┌─────────────────────────────────────────┐")
print("   │  URL: /admin/login                      │")
print("   │  Username   Password                    │")
print("   ├─────────────────────────────────────────┤")
print("   │  admin      akosotto_admin_2025          │")
print("   └─────────────────────────────────────────┘")

# ── Step 6: Start Flask ───────────────────────────────
try:
    from app import app
except Exception as e:
    print(f"\n❌  Failed to load app: {e}")
    import traceback; traceback.print_exc()
    input("Press Enter to exit...")
    sys.exit(1)

PORT = 5000
print(f"\n{'='*54}")
print(f"  🤖  Akosotto starting on http://127.0.0.1:{PORT}")
print(f"  👉  Open that link in your browser NOW")
print(f"  🛑  Press CTRL+C here to stop the server")
print(f"{'='*54}\n")

try:
    app.run(debug=True, host="127.0.0.1", port=PORT, use_reloader=False)
except OSError as e:
    if "Address already in use" in str(e) or "10048" in str(e):
        print(f"\n❌  Port {PORT} is already in use.")
        print(f"    Something else is already running on that port.")
        print(f"\n    FIX: Close any other terminal windows running UON Buddy,")
        print(f"         then try again. Or try a different port:")
        print(f"         Change PORT = 5000 to PORT = 5001 in this file.")
    else:
        print(f"\n❌  Server error: {e}")
    input("\nPress Enter to exit...")
    sys.exit(1)
