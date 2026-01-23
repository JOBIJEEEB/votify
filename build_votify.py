import PyInstaller.__main__
import os
import pyzbar

# 1. Automatically find where pyzbar is installed on your computer
pyzbar_dir = os.path.dirname(pyzbar.__file__)

# 2. Tell PyInstaller to bundle the DLLs from that folder
# We use the separator ';' for Windows.
# This copies all .dll files from your pyzbar installation into a 'pyzbar' folder inside the EXE.
add_binary_arg = f"{pyzbar_dir}/*.dll;pyzbar"

print(f"✅ Found pyzbar at: {pyzbar_dir}")
print("🚀 Starting build process...")

# 3. Run PyInstaller
PyInstaller.__main__.run([
    'Votify.py',                # Your main script
    '--onefile',                # Create a single EXE
    '--noconsole',              # Hide the black window
    f'--add-binary={add_binary_arg}', # Add the missing DLLs
])