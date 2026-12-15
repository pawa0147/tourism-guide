import urllib.request
import json
import sys

sys.stdout.reconfigure(encoding='utf-8')
key = 'AQ.Ab8RN6IBCTrKwtU19uDE_9Aoee7LcOnFg4deh-kxu55hXHXUDw'

prompt = """
You are an expert, local AI Tourist Guide Assistant.
User Query: "I want places in narhe"
Language requested: English

Verified Local Knowledge Context:
No specific local database matches.

Instructions:
1. Answer the user's specific request directly, dynamically, and accurately.
2. For any place recommended or discussed, always include:
   - ⭐ Rating (e.g., 4.6/5 based on real Google reviews)
   - 🕒 Timings (opening and closing hours, best time to visit)
   - 🎟️ Entry Fee (ticket prices for Indians vs Foreigners, parking, camera charges)
   - ✨ Highlights (top 2-3 historical, architectural, or nature highlights)
   - 🍲 Nearby Food (must-try local food or iconic eateries nearby)
   - 🗺️ Google Maps Link (format: https://maps.google.com/?q=ENCODED_NAME)
3. Format with clean WhatsApp/Telegram bold (*bold*), bullet points, and emojis.
4. Keep the response engaging, practical, and conversational for tourists.
"""

url = f'https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={key}'
payload = {
    'contents': [{'parts': [{'text': prompt}]}],
    'generationConfig': {'temperature': 0.4, 'maxOutputTokens': 2048}
}
req = urllib.request.Request(url, data=json.dumps(payload).encode('utf-8'), headers={'Content-Type': 'application/json'}, method='POST')
res = urllib.request.urlopen(req, timeout=15)
data = json.loads(res.read().decode('utf-8'))
text = data['candidates'][0]['content']['parts'][0]['text']
print("FULL TEXT LENGTH:", len(text))
print("--- FULL TEXT START ---")
print(text)
print("--- FULL TEXT END ---")
