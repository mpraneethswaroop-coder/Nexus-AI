#!/usr/bin/env python3
"""
Test script to verify AI Assistant setup
"""

import sys
import os

def test_imports():
    """Test if all required modules can be imported"""
    print("Testing imports...")
    
    try:
        import streamlit as st
        print("✅ Streamlit imported successfully")
    except ImportError as e:
        print(f"❌ Streamlit import failed: {e}")
        return False
    
    try:
        import google.generativeai as genai
        print("✅ Google Generative AI imported successfully")
    except ImportError as e:
        print(f"❌ Google Generative AI import failed: {e}")
        return False
    
    try:
        import pandas as pd
        print("✅ Pandas imported successfully")
    except ImportError as e:
        print(f"❌ Pandas import failed: {e}")
        return False
    
    try:
        import plotly.express as px
        import plotly.graph_objects as go
        print("✅ Plotly imported successfully")
    except ImportError as e:
        print(f"❌ Plotly import failed: {e}")
        return False
    
    try:
        from transformers import AutoTokenizer, AutoModelForSequenceClassification
        print("✅ Transformers imported successfully")
    except ImportError as e:
        print(f"❌ Transformers import failed: {e}")
        return False
    
    return True

def test_database():
    """Test database initialization"""
    print("\nTesting database...")
    
    try:
        from config.db_config import init_db, get_db_connection
        init_db()
        print("✅ Database initialized successfully")
        
        # Test connection
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        print(f"✅ Database tables created: {[table[0] for table in tables]}")
        conn.close()
        return True
    except Exception as e:
        print(f"❌ Database test failed: {e}")
        return False

def test_services():
    """Test service imports"""
    print("\nTesting services...")
    
    try:
        from services.history_service import HistoryService
        from services.calendar_service import CalendarService
        from services.dataset_service import DatasetService
        from services.model_training_service import ModelTrainingService
        from services.analytics_service import AnalyticsService
        print("✅ All services imported successfully")
        return True
    except Exception as e:
        print(f"❌ Services import failed: {e}")
        return False

def test_directories():
    """Test if required directories exist"""
    print("\nTesting directories...")
    
    required_dirs = ["datasets", "models", "logs", "database"]
    for directory in required_dirs:
        if os.path.exists(directory):
            print(f"✅ Directory exists: {directory}")
        else:
            print(f"❌ Directory missing: {directory}")
            return False
    
    return True

def main():
    """Main test function"""
    print("🧪 Testing AI Assistant Setup...\n")
    
    tests = [
        ("Imports", test_imports),
        ("Database", test_database),
        ("Services", test_services),
        ("Directories", test_directories)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        if test_func():
            passed += 1
        print()
    
    print(f"📊 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! Setup is complete.")
        print("\nTo run the application:")
        print("  streamlit run app.py")
    else:
        print("❌ Some tests failed. Please check the setup.")
        print("\nTry running:")
        print("  python setup.py")

if __name__ == "__main__":
    main()
