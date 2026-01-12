try:
    from google import genai
    print("SUCCESS: imported genai from google")
    client = genai.Client(api_key="TEST")
    print("SUCCESS: created client")
except ImportError as e:
    print(f"ERROR: {e}")
except Exception as e:
    print(f"ERROR: {e}")
