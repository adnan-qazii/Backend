"""
Quick setup script for Study Plan feature.
Run this after creating the DynamoDB tables.
"""
import subprocess
import sys
from pathlib import Path

def run_command(description, command):
    """Run a command and report status."""
    print(f"\n{'='*60}")
    print(f"📋 {description}")
    print(f"{'='*60}")
    
    try:
        result = subprocess.run(
            command,
            shell=True,
            check=True,
            capture_output=True,
            text=True
        )
        print(result.stdout)
        if result.stderr:
            print(result.stderr)
        print(f"✅ {description} completed successfully!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed!")
        print(f"Error: {e.stderr}")
        return False

def main():
    """Main setup function."""
    print("\n" + "="*60)
    print("🚀 Study Plan Feature - Quick Setup")
    print("="*60)
    
    # Change to backend directory
    backend_dir = Path(__file__).parent.parent
    
    print(f"\n📁 Working directory: {backend_dir}")
    
    # Step 1: Create tables
    print("\n🔧 Step 1: Creating DynamoDB Tables")
    print("-" * 60)
    
    if not run_command(
        "Create Syllabus Table",
        f"python {backend_dir}/scripts/create_syllabus_table.py"
    ):
        print("\n⚠️  Warning: Syllabus table creation had issues. Continuing...")
    
    if not run_command(
        "Create Study Plan Table",
        f"python {backend_dir}/scripts/create_study_plan_table.py"
    ):
        print("\n⚠️  Warning: Study Plan table creation had issues. Continuing...")
    
    # Step 2: Seed data
    print("\n🌱 Step 2: Seeding Syllabus Data")
    print("-" * 60)
    
    if not run_command(
        "Seed Syllabus Data",
        f"python {backend_dir}/scripts/seed_syllabus.py"
    ):
        print("\n❌ Seeding failed. Please check the error messages above.")
        return False
    
    print("\n" + "="*60)
    print("✅ Study Plan Feature Setup Complete!")
    print("="*60)
    print("\n📝 Next Steps:")
    print("1. Start your backend server: uvicorn app.main:main --reload")
    print("2. Start your frontend: npm run dev")
    print("3. Navigate to /study page in your browser")
    print("4. Generate your first study plan!")
    print("\n📖 For detailed documentation, see STUDY_PLAN_SETUP.md")
    
    return True

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
