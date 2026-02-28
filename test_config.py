import configparser
import os

# Show where we're looking
current_folder = os.getcwd()
print(f"Current folder: {current_folder}")
print()

# Check if file exists
if os.path.exists('config.ini'):
    print("✓ config.ini found!")
else:
    print("✗ config.ini NOT found")
    print("Files here:", os.listdir('.'))
    exit()

# Try to read it
config = configparser.ConfigParser()
config.read('config.ini')

# Show sections
print(f"Sections found: {config.sections()}")
print()

# Check EMAIL section
if 'EMAIL' in config:
    print("✓ EMAIL section found!")
    print(f"  Sender: {config['EMAIL']['sender_email']}")
    print(f"  Receiver: {config['EMAIL']['receiver_email']}")
    print(f"  Password length: {len(config['EMAIL']['sender_password'])} chars")
    
    # Verify password looks right (should be 16 chars, no spaces at start/end)
    pwd = config['EMAIL']['sender_password']
    if len(pwd) == 16 or len(pwd) == 19:  # 16 chars or 19 with spaces
        print("  ✓ Password format looks correct")
    else:
        print(f"  ⚠ Warning: Password is {len(pwd)} characters (should be 16 or 19)")
else:
    print("✗ EMAIL section NOT found!")