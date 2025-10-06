import os
import glob

def check_file_imports(filename):
    with open(filename, 'r') as f:
        lines = f.readlines()
    
    relative_imports = []
    for i, line in enumerate(lines, 1):
        if 'from .' in line:
            relative_imports.append((i, line.strip()))
    
    if relative_imports:
        print(f"\n{filename}:")
        for line_num, line in relative_imports:
            print(f"  Line {line_num}: {line}")
    
    return len(relative_imports)

# Check all Python files
total_issues = 0
for file in glob.glob("*.py"):
    total_issues += check_file_imports(file)

if total_issues == 0:
    print("No relative imports found! Ready to run.")
else:
    print(f"\nFound {total_issues} relative import(s) to fix.")