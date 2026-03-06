import subprocess

def verify_email_domain(email):
    domain = email.split('@')[-1]
    try:
        # Use host command which is typically available
        result = subprocess.run(['host', '-t', 'mx', domain], capture_output=True, text=True, timeout=5)
        return result.returncode == 0 and 'mail is handled' in result.stdout
    except Exception:
        return False

if __name__ == '__main__':
    print(f"JiraFlow Prospect test@atlassian.com MX valid: {verify_email_domain('test@atlassian.com')}")
