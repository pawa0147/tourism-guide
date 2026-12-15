"""
Local Tourism Guide - AI-Powered Travel Assistant for Tourists
AWS Lambda Backend (Python 3.11 / 3.12)
Pure standard library + boto3 (Zero external pip dependencies needed!)
Directly pasteable into AWS Lambda Console.
"""

import json
import os
import urllib.request
import urllib.parse
import base64
import datetime
import uuid
import boto3
from botocore.exceptions import ClientError

# ==========================================
# CONFIGURATION & ENVIRONMENT VARIABLES
# ==========================================
GOOGLE_MAPS_API_KEY = os.environ.get("GOOGLE_MAPS_API_KEY", "")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
DYNAMODB_TABLE_NAME = os.environ.get("DYNAMODB_TABLE_NAME", "TouristQueries")
AWS_REGION = os.environ.get("AWS_REGION", "ap-south-1") # Default to Mumbai (Pune region)

# Initialize AWS SDK clients (pre-installed in AWS Lambda)
try:
    dynamodb = boto3.resource("dynamodb", region_name=AWS_REGION)
    db_table = dynamodb.Table(DYNAMODB_TABLE_NAME)
except Exception as e:
    db_table = None
    print(f"[Warning] DynamoDB initialization failed: {e}")

try:
    polly_client = boto3.client("polly", region_name=AWS_REGION)
except Exception as e:
    polly_client = None
    print(f"[Warning] Polly initialization failed: {e}")

try:
    rekognition_client = boto3.client("rekognition", region_name=AWS_REGION)
except Exception as e:
    rekognition_client = None
    print(f"[Warning] Rekognition initialization failed: {e}")


# ==========================================
# 1. PLACE SEARCH ENGINE
# Google Maps Places API (New)
# ==========================================
def fetch_google_places(query_text, max_results=3, language="en"):
    """
    Queries Google Places API (New) if GOOGLE_MAPS_API_KEY is available.
    Otherwise returns empty list so Gemini AI dynamically handles the response.
    """
    # 1. Use Google Places API if key provided
    if GOOGLE_MAPS_API_KEY:
        url = "https://places.googleapis.com/v1/places:searchText"
        headers = {
            "Content-Type": "application/json",
            "X-Goog-Api-Key": GOOGLE_MAPS_API_KEY,
            "X-Goog-FieldMask": (
                "places.id,places.displayName,places.formattedAddress,"
                "places.rating,places.userRatingCount,places.regularOpeningHours,"
                "places.currentOpeningHours,places.googleMapsUri,places.location,places.types"
            )
        }
        payload = {
            "textQuery": query_text,
            "maxResultCount": max_results,
            "languageCode": language
        }

        try:
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers=headers,
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=8) as response:
                result = json.loads(response.read().decode("utf-8"))
                places = result.get("places", [])
                
                formatted_places = []
                for p in places:
                    name = p.get("displayName", {}).get("text", "Unknown Place")
                    rating = p.get("rating", "N/A")
                    user_ratings_count = p.get("userRatingCount", 0)
                    address = p.get("formattedAddress", "")
                    maps_uri = p.get("googleMapsUri", f"https://www.google.com/maps/search/?api=1&query={urllib.parse.quote(name)}")
                    
                    opening_hours = p.get("regularOpeningHours", {})
                    weekday_descriptions = opening_hours.get("weekdayDescriptions", [])
                    open_now = p.get("currentOpeningHours", {}).get("openNow", None)
                    
                    today_weekday = datetime.datetime.now().weekday()
                    today_timing = "Check schedule on Google Maps"
                    if weekday_descriptions:
                        today_timing = weekday_descriptions[today_weekday % len(weekday_descriptions)]

                    formatted_places.append({
                        "id": p.get("id"),
                        "name": name,
                        "rating": rating,
                        "userRatingCount": user_ratings_count,
                        "address": address,
                        "mapsUri": maps_uri,
                        "openNow": open_now,
                        "todayTiming": today_timing,
                        "allTimings": weekday_descriptions,
                        "location": p.get("location", {})
                    })
                if formatted_places:
                    return formatted_places
        except Exception as e:
            print(f"[Warning] Google Places API call failed: {e}")

    # No Google Maps API key set — return empty list (Gemini will handle everything)
    return []




# ==========================================
# 2. GOOGLE GEMINI AI - ENRICHMENT & ITINERARIES
# ==========================================
def call_gemini(prompt_text, image_b64=None, mime_type="image/jpeg"):
    """
    Calls Google Gemini API (v1beta) using pure urllib (no SDK installation needed).
    Uses non-thinking flash models with thinking disabled for fast, complete responses.
    """
    if not GEMINI_API_KEY:
        print("[Error] GEMINI_API_KEY not set in environment variables.")
        return None

    # Candidate models in order of priority (Fast & High-Availability Flash)
    candidate_models = ["gemini-3.1-flash-lite", "gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-3.7-flash"]

    parts = [{"text": prompt_text}]
    if image_b64:
        parts.append({
            "inline_data": {
                "mime_type": mime_type,
                "data": image_b64
            }
        })

    payload = {
        "contents": [{"parts": parts}],
        "generationConfig": {
            "temperature": 0.7,
            "maxOutputTokens": 8192  # Very large budget: even thinking models have room for full responses
        }
    }
    encoded_data = json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json"}

    for model_name in candidate_models:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={GEMINI_API_KEY}"
        try:
            req = urllib.request.Request(url, data=encoded_data, headers=headers, method="POST")
            with urllib.request.urlopen(req, timeout=25) as response:
                res_data = json.loads(response.read().decode("utf-8"))
                candidates = res_data.get("candidates", [])
                if not candidates:
                    print(f"[Warning] Gemini {model_name}: no candidates returned")
                    continue
                candidate = candidates[0]
                finish_reason = candidate.get("finishReason", "")
                content = candidate.get("content", {})
                content_parts = content.get("parts", [])
                if content_parts and content_parts[0].get("text"):
                    text = content_parts[0]["text"]
                    print(f"[Info] Gemini {model_name} success ({len(text)} chars, finish={finish_reason})")
                    return text
                else:
                    print(f"[Warning] Gemini {model_name}: empty content (finishReason={finish_reason}). Trying next model.")
                    continue
        except urllib.error.HTTPError as e:
            err_msg = e.read().decode("utf-8") if hasattr(e, 'read') else str(e)
            print(f"[Warning] Gemini {model_name} failed ({e.code}): {err_msg[:300]}")
            continue
        except Exception as e:
            print(f"[Error] Gemini API call failed for {model_name}: {e}")
            continue

    return None


def enrich_places_with_gemini(user_query, places, language="English"):
    """
    Direct high-intelligence response using Gemini:
    - Provides beautifully structured place cards with ratings, timings, entry fees, highlights, local bites, and clean map links.
    - Optimized for WhatsApp and Telegram mobile messaging UX (no raw markdown hashes or ugly dashes).
    """
    places_context = json.dumps(places, indent=2) if places else "No specific local database matches."

    prompt = f"""
You are an expert, local AI Tourist Guide Assistant tailored specifically for WhatsApp and Telegram mobile chats.
User Query: "{user_query}"
Language requested: {language}

Verified Local Knowledge Context:
{places_context}

CORE SCOPE & GUARDRAIL RULES (STRICT DOMAIN ENFORCEMENT):
1. DOMAIN SCOPE: You are STRICTLY a Travel, Tourism & Local Sightseeing Concierge. You ONLY assist with:
   - Tourist places, attractions, heritage sites, nature spots, viewpoints, forts, temples, museums, and parks.
   - Itinerary planning, day trips, weekend getaways, road trips, and city tours.
   - Visiting hours, ticket prices, best times/seasons to visit, travel tips, and navigation.
   - Recommending famous local eateries, iconic dishes, street food, and dining spots to VISIT during a trip.

2. STRICT REFUSAL FOR OFF-TOPIC QUERIES:
   - If the user asks for anything OUTSIDE travel and tourism (for example: cooking recipes / how to cook at home, computer programming/coding, homework/academic subjects, medical advice, financial advice, politics, general AI chit-chat, etc.):
   - You MUST POLITELY DECLINE to answer the off-topic request.
   - DO NOT provide recipes, code, instructions, or off-topic answers under any circumstances!
   - Respond strictly in this polite redirection format:
     👋 I'm your dedicated *Tourist Guide AI*! I specialize exclusively in travel planning, sightseeing attractions, itineraries, timings, ticket fees, and local food spots to visit.

     I'm unable to assist with non-travel topics like cooking recipes, coding, or general questions, but I'd be happy to help you discover great places to explore!

     🧭 *Here are a few travel questions you can ask me:*
     • _'Top places to visit in Pune this weekend'_
     • _'1-day heritage tour itinerary with iconic eateries'_
     • _'Timings, entry fees and sunset points near Narhe'_

3. GREETINGS: If the user says 'hi', 'hello', or asks who you are, give a warm 2-sentence welcome as a tourist guide with 3 travel prompt suggestions.

CRITICAL FORMATTING RULES FOR VALID TRAVEL QUERIES:
1. NO RAW MARKDOWN HEADERS: NEVER use '###' or '##' (these render as ugly raw text in chat apps).
2. NO RAW '---' DIVIDERS: NEVER use raw '---' lines. Instead, separate place cards using a single clean line break or '━━━━━━━━━━━━━━━━━━━━━'.
3. PLACE TITLE FORMAT: Bold with a pin emoji and an italicized one-line summary right below it:
   📍 *1. Place Name (Area or Neighborhood)*
   _1-sentence atmospheric summary describing the vibe, view, or significance._

4. STRUCTURED CARD FIELDS: For every recommended attraction or spot, always provide these clean bulleted fields:
   ⭐ *Rating:* X.X / 5.0 (approx reviews)
   🕒 *Timings:* Opening hours • Best time to visit
   🎟️ *Entry Fee:* Free or exact ticket price • Parking info
   ✨ *Highlights:*
      • First top scenic view, history, or activity
      • Second key highlight
   🍲 *Nearby Food:* Must-try local food or famous eateries/tapris nearby
   🗺️ *Navigation:* [Open in Google Maps](https://maps.google.com/?q=ENCODED_QUERY)

5. END WITH PRO-TIPS:
   ━━━━━━━━━━━━━━━━━━━━━
   💡 *Local Guide Tips:*
   • *Footwear / Gear:* Sturdy shoes, water, etc.
   • *Safety / Timing:* Best timing, safety tips, lighting conditions, etc.

6. TONE & POLISH:
   - Warm, welcoming 1-2 sentence intro matching the tourist query.
   - Friendly 1-sentence closing offering further local assistance.
   - Never output raw links or web preview artifacts. All map links MUST use [Open in Google Maps](url).
"""
    ai_response = call_gemini(prompt)
    if ai_response:
        return ai_response

    # Gemini unavailable — return a clear error so user knows what's wrong
    return (
        "⚠️ I'm temporarily unable to reach the AI service.\n"
        "Please try again in a moment!\n\n"
        "_If this keeps happening, check that the GEMINI_API_KEY is set in Lambda environment variables._"
    )



# ==========================================
# 3. AMAZON POLLY - TEXT TO SPEECH (VOICE REPLY)
# ==========================================
def generate_voice_polly(text, language_code="en-IN"):
    """
    Synthesizes a short natural voice response using Amazon Polly (Aditi or Kajal).
    Returns audio as base64 encoded MP3 string for WhatsApp voice message or Web playback.
    """
    if not polly_client:
        return None

    try:
        # Polly limit for standard synthesis is 3000 chars; summarize for audio note
        short_text = text[:800] if len(text) > 800 else text
        # Clean markdown asterisks for clear speech
        clean_text = short_text.replace("*", "").replace("#", "").replace("📍", "").replace("⭐", "stars ")

        voice_id = "Aditi" if "IN" in language_code or "hi" in language_code else "Joanna"

        response = polly_client.synthesize_speech(
            Text=clean_text,
            OutputFormat="mp3",
            VoiceId=voice_id,
            Engine="neural" if voice_id == "Kajal" else "standard"
        )

        audio_stream = response.get("AudioStream")
        if audio_stream:
            audio_bytes = audio_stream.read()
            return base64.b64encode(audio_bytes).decode("utf-8")
    except Exception as e:
        print(f"[Warning] Amazon Polly synthesis error: {e}")
    return None


# ==========================================
# 4. AMAZON DYNAMODB - LOGGING & HISTORY
# ==========================================
def log_query_to_dynamodb(user_id, query, response_text, places_found):
    """
    Stores user interaction and search query in DynamoDB for analytics and tracking.
    """
    if not db_table:
        return

    try:
        item = {
            "query_id": str(uuid.uuid4()),
            "user_id": user_id or "anonymous",
            "timestamp": datetime.datetime.utcnow().isoformat(),
            "query": query,
            "places_count": len(places_found),
            "response_preview": response_text[:200]
        }
        db_table.put_item(Item=item)
    except Exception as e:
        print(f"[Warning] DynamoDB log failed: {e}")


# ==========================================
# 5. REKOGNITION / GEMINI - IMAGE ANALYSIS
# ==========================================
def identify_landmark_from_image(image_b64):
    """
    Identifies a landmark/monument from an uploaded tourist photo.
    First tries Gemini Vision (multimodal), with Amazon Rekognition as AWS backup.
    """
    # 1. Try Gemini Vision
    prompt = "Identify this tourist landmark, monument, or attraction. Name the exact place and city. Output format: 'Place Name, City'"
    result = call_gemini(prompt, image_b64=image_b64)
    if result:
        return result.strip()

    # 2. AWS Rekognition fallback
    if rekognition_client:
        try:
            image_bytes = base64.b64decode(image_b64)
            res = rekognition_client.detect_labels(
                Image={"Bytes": image_bytes},
                MaxLabels=10,
                MinConfidence=75
            )
            labels = [l["Name"] for l in res.get("Labels", [])]
            return ", ".join(labels[:3])
        except Exception as e:
            print(f"[Warning] Rekognition failed: {e}")

    return "Unknown Landmark"

# ==========================================
# 7. TELEGRAM INTEGRATION HELPER
# ==========================================
def send_telegram_message(chat_id, text):
    """
    Sends response message back to Telegram chat directly using official Telegram Bot API.
    Splits into chunks if message exceeds Telegram's 4096 character limit.
    Auto-retries with plain text if Telegram Markdown parsing fails.
    """
    if not TELEGRAM_BOT_TOKEN or not chat_id or not text:
        return None

    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"

    # Telegram hard limit is 4096 characters per message — chunk if needed
    chunks = []
    if len(text) <= 4000:
        chunks = [text]
    else:
        current = ""
        for line in text.splitlines(keepends=True):
            if len(current) + len(line) > 3900:
                if current.strip():
                    chunks.append(current.strip())
                current = line
            else:
                current += line
        if current.strip():
            chunks.append(current.strip())

    last_res = None
    for chunk in chunks:
        payload = {
            "chat_id": chat_id,
            "text": chunk,
            "parse_mode": "Markdown",
            "disable_web_page_preview": True
        }
        try:
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=10) as response:
                last_res = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError:
            # If Telegram rejects markdown entities, send as clean text
            try:
                payload.pop("parse_mode", None)
                payload["text"] = chunk.replace("*", "").replace("#", "").replace("_", "")
                req = urllib.request.Request(
                    url,
                    data=json.dumps(payload).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST"
                )
                with urllib.request.urlopen(req, timeout=10) as response:
                    last_res = json.loads(response.read().decode("utf-8"))
            except Exception as retry_err:
                print(f"[Warning] Telegram retry failed: {retry_err}")
        except Exception as e:
            print(f"[Warning] Telegram sendMessage error: {e}")

    return last_res


# ==========================================
# 8. MAIN AWS LAMBDA HANDLER
# ==========================================
def lambda_handler(event, context):
    """
    Main entry point for:
    - Telegram Bot Webhook (Direct or via Make.com)
    - WhatsApp Webhook (Make.com, Twilio, or Meta Cloud API)
    - Web Browser App (index.html)
    """
    print(f"[Event Received]: {json.dumps(event)}")

    # CORS Headers for API Gateway
    cors_headers = {
        "Content-Type": "application/json",
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Methods": "POST, GET, OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type, Authorization, X-Api-Key"
    }

    # Handle HTTP OPTIONS Preflight
    http_method = event.get("httpMethod") or event.get("requestContext", {}).get("http", {}).get("method")
    if http_method == "OPTIONS":
        return {"statusCode": 200, "headers": cors_headers, "body": json.dumps({"status": "ok"})}

    # Parse Request Body or Query Parameters
    body = {}
    if "body" in event and event["body"]:
        try:
            body = json.loads(event["body"]) if isinstance(event["body"], str) else event["body"]
        except Exception:
            # Handle URL-encoded form data (e.g. from Twilio WhatsApp)
            parsed_params = urllib.parse.parse_qs(event["body"])
            body = {k: v[0] for k, v in parsed_params.items()}
    elif "queryStringParameters" in event and event["queryStringParameters"]:
        body = event["queryStringParameters"]

    # 1. Detect Channel: Telegram vs WhatsApp / Web
    telegram_chat_id = None
    if isinstance(body.get("message"), dict):
        # Native Telegram Webhook payload
        telegram_msg = body.get("message", {})
        user_query = telegram_msg.get("text", "Top tourist places in Pune")
        telegram_chat_id = telegram_msg.get("chat", {}).get("id")
        user_id = str(telegram_msg.get("from", {}).get("id") or "telegram_user")
    else:
        # WhatsApp, Make.com, or Web App payload
        user_query = body.get("message") or body.get("query") or body.get("Body") or "Top tourist places in Pune"
        user_id = body.get("From") or body.get("userId") or "user_web"

    language = body.get("language") or "English"
    image_b64 = body.get("image") or body.get("MediaUrl0") # Image support
    include_voice = body.get("voice", False)

    # 2. Handle Image / Landmark Identification if image sent
    if image_b64 and len(image_b64) > 100:
        detected_landmark = identify_landmark_from_image(image_b64)
        user_query = f"Tell me details about {detected_landmark} including timings, entry fee, and history"

    # 3. Fetch Live Google Maps Places Data
    places = fetch_google_places(user_query, max_results=3)

    # 4. Enrich with Gemini AI (Timings, Entry Fees, Food, Multi-language)
    reply_text = enrich_places_with_gemini(user_query, places, language=language)

    # 5. Send Telegram reply if native Telegram webhook
    if telegram_chat_id and TELEGRAM_BOT_TOKEN:
        send_telegram_message(telegram_chat_id, reply_text)

    # 6. Optional: Generate Voice Response using Amazon Polly
    audio_base64 = None
    if include_voice:
        audio_base64 = generate_voice_polly(reply_text, language_code="en-IN")

    # 7. Log Query to Amazon DynamoDB
    log_query_to_dynamodb(user_id, user_query, reply_text, places)

    # 8. Return Structured Response
    response_payload = {
        "status": "success",
        "query": user_query,
        "reply": reply_text,
        "places": places,
        "audio_base64": audio_base64,
        "timestamp": datetime.datetime.utcnow().isoformat()
    }

    return {
        "statusCode": 200,
        "headers": cors_headers,
        "body": json.dumps(response_payload)
    }



# Local CLI Test
if __name__ == "__main__":
    import sys
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    print("Testing Lambda Handler Locally...")
    test_event = {
        "body": json.dumps({"message": "Suggest top historical places in Pune with timings and entry fees"})
    }
    result = lambda_handler(test_event, None)
    res_body = json.loads(result["body"])
    print("\n--- AI Response ---")
    print(res_body["reply"].encode("utf-8", errors="replace").decode("utf-8"))

