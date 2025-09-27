#!/usr/bin/env python3
"""
Database Checker for Help mee!!! Symptom Logger
This script allows you to inspect the SQLite database contents
"""

import sqlite3
import json
from datetime import datetime

def check_database():
    """Check and display database contents"""
    try:
        # Connect to database
        conn = sqlite3.connect('symptom_logger.db')
        cursor = conn.cursor()
        
        print("🔍 Help mee!!! Database Inspector")
        print("=" * 50)
        
        # Check if table exists
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        
        if not tables:
            print("❌ No tables found in database")
            return
        
        print(f"📊 Tables found: {[table[0] for table in tables]}")
        print()
        
        # Get table schema
        cursor.execute("PRAGMA table_info(submissions);")
        columns = cursor.fetchall()
        
        print("📋 Table Schema (submissions):")
        for col in columns:
            print(f"  - {col[1]} ({col[2]})")
        print()
        
        # Count total submissions
        cursor.execute("SELECT COUNT(*) FROM submissions;")
        total_count = cursor.fetchone()[0]
        print(f"📈 Total Submissions: {total_count}")
        
        if total_count == 0:
            print("📝 No submissions found. Try using the web interface first!")
            return
        
        print()
        print("📋 Recent Submissions:")
        print("-" * 80)
        
        # Get recent submissions
        cursor.execute("""
            SELECT id, timestamp, age, conditions, symptoms, risk_score, 
                   emergency_level, suggestions, reasoning
            FROM submissions 
            ORDER BY timestamp DESC 
            LIMIT 10
        """)
        
        submissions = cursor.fetchall()
        
        for i, submission in enumerate(submissions, 1):
            print(f"\n🔸 Submission #{submission[0]} (Entry {i})")
            print(f"   📅 Time: {submission[1]}")
            print(f"   👤 Age: {submission[2]}")
            
            # Parse JSON fields with error handling
            try:
                conditions = json.loads(submission[3]) if submission[3] else []
            except json.JSONDecodeError:
                conditions = [submission[3]] if submission[3] else []
            
            try:
                symptoms = json.loads(submission[4]) if submission[4] else []
            except json.JSONDecodeError:
                symptoms = [{"name": "Unknown", "severity": "Unknown"}]
            
            try:
                suggestions = json.loads(submission[6]) if submission[6] else []
            except json.JSONDecodeError:
                suggestions = [submission[6]] if submission[6] else []
            
            print(f"   🏥 Conditions: {', '.join(conditions) if conditions else 'None'}")
            print(f"   🩺 Symptoms: {len(symptoms)} symptoms")
            for symptom in symptoms:
                print(f"      - {symptom['name']} ({symptom['severity']})")
            
            print(f"   📊 Risk Score: {submission[5]}")
            print(f"   🚨 Emergency Level: {submission[7]}")
            print(f"   💡 Suggestions: {len(suggestions)} recommendations")
            for suggestion in suggestions[:2]:  # Show first 2 suggestions
                print(f"      - {suggestion}")
            if len(suggestions) > 2:
                print(f"      ... and {len(suggestions) - 2} more")
            
            print(f"   🧠 Reasoning: {submission[8]}")
            print("-" * 80)
        
        # Statistics
        print("\n📊 Database Statistics:")
        print("-" * 30)
        
        # Emergency level distribution
        cursor.execute("SELECT emergency_level, COUNT(*) FROM submissions GROUP BY emergency_level;")
        emergency_stats = cursor.fetchall()
        
        print("🚨 Emergency Level Distribution:")
        for level, count in emergency_stats:
            print(f"   {level.capitalize()}: {count} submissions")
        
        # Age distribution
        cursor.execute("SELECT AVG(age), MIN(age), MAX(age) FROM submissions;")
        age_stats = cursor.fetchone()
        print(f"\n👥 Age Statistics:")
        print(f"   Average: {age_stats[0]:.1f} years")
        print(f"   Range: {age_stats[1]} - {age_stats[2]} years")
        
        # Risk score statistics
        cursor.execute("SELECT AVG(risk_score), MIN(risk_score), MAX(risk_score) FROM submissions;")
        risk_stats = cursor.fetchone()
        print(f"\n📈 Risk Score Statistics:")
        print(f"   Average: {risk_stats[0]:.1f}")
        print(f"   Range: {risk_stats[1]} - {risk_stats[2]}")
        
        conn.close()
        print("\n✅ Database check completed successfully!")
        
    except sqlite3.Error as e:
        print(f"❌ Database error: {e}")
    except Exception as e:
        print(f"❌ Error: {e}")

def clear_database():
    """Clear all submissions (use with caution!)"""
    try:
        conn = sqlite3.connect('symptom_logger.db')
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM submissions;")
        conn.commit()
        conn.close()
        
        print("🗑️ All submissions cleared from database!")
        
    except Exception as e:
        print(f"❌ Error clearing database: {e}")

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--clear":
        confirm = input("⚠️ Are you sure you want to clear all submissions? (yes/no): ")
        if confirm.lower() == 'yes':
            clear_database()
        else:
            print("❌ Operation cancelled")
    else:
        check_database()
