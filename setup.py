#!/usr/bin/env python3
"""
Setup script for AI Assistant application
"""

import subprocess
import sys
import os

def install_requirements():
    """Install required packages"""
    print("Installing required packages...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ All packages installed successfully!")
    except subprocess.CalledProcessError as e:
        print(f"❌ Error installing packages: {e}")
        return False
    return True

def create_directories():
    """Create necessary directories"""
    directories = ["datasets", "models", "logs", "database"]
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        print(f"✅ Created directory: {directory}")

def initialize_database():
    """Initialize the database"""
    print("Initializing database...")
    try:
        from config.db_config import init_db
        init_db()
        print("✅ Database initialized successfully!")
    except Exception as e:
        print(f"❌ Error initializing database: {e}")
        return False
    return True

def main():
    """Main setup function"""
    print("🚀 Setting up AI Assistant...")
    
    # Install requirements
    if not install_requirements():
        print("❌ Setup failed during package installation")
        return
    
    # Create directories
    create_directories()
    
    # Initialize database
    if not initialize_database():
        print("❌ Setup failed during database initialization")
        return
    
    print("\n🎉 Setup completed successfully!")
    print("\nTo run the application:")
    print("  streamlit run app.py")
    print("\nMake sure to configure your API keys in the app.py file if needed.")

if __name__ == "__main__":
    main()
