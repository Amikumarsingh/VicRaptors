import json
import os
import sys

# Fix Windows console encoding
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

def check_repair_results():
    """Check what Agent 2 did and display results."""
    
    print("=" * 60)
    print("AGENT 2 REPAIR VERIFICATION")
    print("=" * 60)
    
    # 1. Check last patch result
    patch_result_path = "run_state/last_patch_result.json"
    if os.path.exists(patch_result_path):
        with open(patch_result_path) as f:
            result = json.load(f)
        
        print("\n📋 PATCH RESULT:")
        print(f"  Task ID: {result.get('task_id')}")
        print(f"  Status: {result.get('status')}")
        print(f"  Modified Files: {result.get('modified_files', [])}")
    else:
        print("\n❌ No patch result found")
        return
    
    # 2. Check the task that was attempted
    tasks_path = "run_state/repair_tasks.json"
    if os.path.exists(tasks_path):
        with open(tasks_path) as f:
            tasks = json.load(f)
        
        task_id = result.get('task_id')
        task = next((t for t in tasks if t['task_id'] == task_id), None)
        
        if task:
            print(f"\n🔍 ATTEMPTED FIX FOR:")
            print(f"  Bug Type: {task.get('bug_type')}")
            print(f"  File: {task.get('primary_file')}")
            print(f"  Line: {task.get('line')}")
            print(f"  Error: {task.get('error_message', '')[:100]}...")
    
    # 3. Check metadata
    metadata_path = "run_state/metadata.json"
    if os.path.exists(metadata_path):
        with open(metadata_path) as f:
            metadata = json.load(f)
        
        print(f"\n📊 ORIGINAL TEST RESULTS:")
        print(f"  Total Tests: {metadata.get('total_tests')}")
        print(f"  Passed: {metadata.get('passed')}")
        print(f"  Failed: {metadata.get('failed')}")
        print(f"  Status: {metadata.get('status')}")
    
    print("\n" + "=" * 60)
    print("💡 NEXT STEPS:")
    print("=" * 60)
    print("1. Re-run tests to verify the fix:")
    print("   python verify_fix.py --retest")
    print("\n2. View the modified file in the cloned repo")
    print("\n3. Check run_state/failures.json for remaining issues")
    print("=" * 60)


if __name__ == "__main__":
    check_repair_results()
