import re

# Read the file
with open('app_simple.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Fix indentation for Flask routes - they should not be indented
# Find all instances of incorrectly indented @app.route
content = re.sub(r'^    (@app\.route.*?)\n', r'\1\n', content, flags=re.MULTILINE)
content = re.sub(r'^    (@log_function.*?)\n', r'\1\n', content, flags=re.MULTILINE)
content = re.sub(r'^    (def \w+\(.*?\):)\n', r'\1\n', content, flags=re.MULTILINE)

# Write back
with open('app_simple_fixed.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("Fixed indentation issues")
