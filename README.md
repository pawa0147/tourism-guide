# 🧭 Local Tourism Guide - AI-Powered Travel Assistant for Tourists
> **Discover | Plan | Explore | Real Travel Experiences using AI + AWS**  
> *Built for AWS Hackathon / Cloud Computing Projects*

[![AWS Lambda](https://img.shields.io/badge/AWS-Lambda-orange?logo=amazon-aws)](https://aws.amazon.com/lambda/)
[![Amazon API Gateway](https://img.shields.io/badge/AWS-API%20Gateway-red?logo=amazon-aws)](https://aws.amazon.com/api-gateway/)
[![Amazon DynamoDB](https://img.shields.io/badge/AWS-DynamoDB-blue?logo=amazon-aws)](https://aws.amazon.com/dynamodb/)
[![Amazon Polly](https://img.shields.io/badge/AWS-Polly-yellow?logo=amazon-aws)](https://aws.amazon.com/polly/)
[![Google Gemini](https://img.shields.io/badge/AI-Google%20Gemini-4285F4?logo=google)](https://aistudio.google.com/)
[![Google Maps](https://img.shields.io/badge/Maps-Google%20Places-34A853?logo=google-maps)](https://maps.google.com/)
[![WhatsApp](https://img.shields.io/badge/Chat-WhatsApp-25D366?logo=whatsapp)](https://www.whatsapp.com/)

---

## 📌 1. Project Overview & Problem Statement

Tourists visiting a new city often struggle with:
- Finding verified, up-to-date **opening & closing timings**.
- Knowing exact **ticket entry fees** (differences between Indians vs Foreigners, parking, camera charges).
- Navigating to tourist spots with real **Google Maps links**.
- Finding authentic **nearby local food** (e.g., Pune's famous Pithla Bhakri, Sujata Mastani, Chitale Bakarwadi).
- Getting personalized **1-day or 2-day itineraries**.

### 💡 The Solution
A **serverless AI travel assistant** accessible directly via **WhatsApp** (text, voice note, or photos) and a **web browser interface**. It fetches live ratings, real-time timings, verified ticket fees, and generates custom itineraries using **AWS Serverless** and **Google AI**.

---

## 🏛️ 2. End-to-End System Architecture

```
┌────────────────────────────────────────────────────────┐
│ Tourist Input via WhatsApp / Web                       │
│ (Text query, Voice note, or Landmark Photo)            │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│ WhatsApp Webhook: Make.com / Twilio / Meta Cloud API   │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│ Amazon API Gateway (HTTP/REST API - /tourist-assistant)│
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│ AWS Lambda Backend Logic (Python 3.12 / 3.11)          │
│ • Zero external build tools (Pure standard lib + boto3)│
└───────┬───────────────────────────────┬────────────────┘
        │                               │
        ▼                               ▼
┌───────────────────────────────┐ ┌─────────────────────────────────┐
│ Hybrid Places Engine:         │ │ AI Enrichment & Vision:         │
│ • Google Places API (New) OR  │ │ • Google Gemini 1.5 Flash       │
│ • Gemini Search Grounding +   │ │ • Ticket fees & food discovery  │
│ • Curated Ground-Truth DB     │ │ • Amazon Rekognition / Vision   │
│ • Live Ratings, Timings & URLs│ │ • Multilingual (EN, HI, MR)     │
└───────────────────────────────┘ └─────────────────────────────────┘
        │                               │
        ▼                               ▼
┌───────────────────────────────┐ ┌─────────────────────────────────┐
│ Amazon DynamoDB (Database)    │ │ Amazon Polly (Text-to-Speech)   │
│ • Query logging & analytics   │ │ • Voice note audio generation   │
│ • User session tracking       │ │   (Aditi / Kajal voice)         │
└───────────────────────────────┘ └─────────────────────────────────┘
```

---

## 🚀 3. Step-by-Step AWS Setup Guide

### Step 3.1: Create Amazon DynamoDB Table
1. Log in to the [AWS Management Console](https://console.aws.amazon.com/).
2. Select your region (e.g. **Asia Pacific (Mumbai) `ap-south-1`** or **US East `us-east-1`**).
3. Search for **DynamoDB** > click **Create table**:
   - **Table name**: `TouristQueries`
   - **Partition key**: `query_id` (Type: **String**)
   - **Capacity mode**: Select **On-demand** (Free-tier friendly).
4. Click **Create table**.

---

### Step 3.2: Create IAM Role for Lambda
1. Search for **IAM** in AWS Console > **Roles** > **Create role**.
2. Select **AWS service** > Choose **Lambda** > Click **Next**.
3. Under **Add permissions**, search and select:
   - `AWSLambdaBasicExecutionRole` (writes logs to CloudWatch)
   - `AmazonDynamoDBFullAccess` (stores queries in DynamoDB)
   - `AmazonPollyReadOnlyAccess` (generates voice audio)
   - `AmazonRekognitionReadOnlyAccess` (optional photo recognition)
4. Name the role: `LocalTourismGuideLambdaRole` > Click **Create role**.

---

### Step 3.3: Create AWS Lambda Function
1. Go to **Lambda** > click **Create function**:
   - Choose **Author from scratch**
   - **Function name**: `LocalTourismGuideBackend`
   - **Runtime**: **Python 3.12** (or Python 3.11)
   - **Architecture**: `x86_64`
   - **Execution role**: Choose *Use an existing role* > select `LocalTourismGuideLambdaRole`.
2. Click **Create function**.

#### Uploading Code:
3. Under the **Code** tab, open `lambda_function.py`.
4. Copy the entire content of [`lambda_function.py`](./lambda_function.py) from this repository and paste it into the editor.
5. Click **Deploy**.

#### Adjust Timeout:
6. Go to **Configuration** tab > **General configuration** > **Edit**:
   - Change **Timeout** to **0 min 30 sec** (allows AI and search requests sufficient time to respond).
   - Set **Memory** to **256 MB**.
   - Click **Save**.

#### Configure Environment Variables:
7. Go to **Configuration** tab > **Environment variables** > **Edit** > **Add environment variable**:
   | Key | Value | Description |
   | :--- | :--- | :--- |
   | `GEMINI_API_KEY` | `AIzaSy...` | Free API key from [Google AI Studio](https://aistudio.google.com/) *(No credit card needed)* |
   | `DYNAMODB_TABLE_NAME`| `TouristQueries` | Name of your DynamoDB table |
   | `GOOGLE_MAPS_API_KEY`| `AIzaSy...` | *(Optional)* Google Places API key. If left blank, the hybrid engine runs automatically! |
   *(Note: Do **NOT** add `AWS_REGION` here. AWS Lambda automatically sets this variable for you!)*
8. Click **Save**.

---

### Step 3.4: Create Amazon API Gateway (Public Endpoint)
1. Search for **API Gateway** in AWS Console.
2. Under **HTTP API**, click **Build**:
   - **API name**: `TourismGuideAPI`
3. Click **Next** to configure routes:
   - **Method**: `ANY` (or `POST`)
   - **Resource path**: `/tourist-assistant`
   - **Integration**: Select **Lambda**, then choose `LocalTourismGuideBackend`.
4. Click **Next**, keep default stage (`$default` with Auto-deploy enabled), and click **Create**.
5. **Enable CORS**:
   - In the left sidebar, click **CORS** > click **Configure**:
     - **Access-Control-Allow-Origin**: `*`
     - **Access-Control-Allow-Methods**: `GET`, `POST`, `OPTIONS`
     - **Access-Control-Allow-Headers**: `*`
   - Click **Save**.
6. Copy your **Invoke URL**:
   ```
   https://<api-id>.execute-api.ap-south-1.amazonaws.com/tourist-assistant
   ```

---

---

## ✈️ 4. Chat Interface: Telegram Bot (Easiest & 100% Free) or WhatsApp

You can use **Telegram** (takes 2 minutes, no verification needed, 100% free) or **WhatsApp**. Both are fully supported!

### 🌟 Option 1: Telegram Bot (Recommended - Zero Setup Hassle)

1. **Create your Bot in 30 Seconds**:
   - Open Telegram on phone/web and search for **`@BotFather`**.
   - Send: `/newbot`
   - Give it a name (e.g. `My Tourist Guide AI`).
   - Give it a username (e.g. `pune_tourism_ai_bot`).
   - `@BotFather` will give you an **API Token** like: `7123456789:AAH...`

2. **Connect Telegram to AWS API Gateway (Direct Webhook - No middleman!)**:
   - In AWS Lambda > **Configuration** > **Environment variables**:
     - Add `TELEGRAM_BOT_TOKEN` = *(paste your token)*
   - In your browser, open this URL (replace with your token and your API Gateway URL):
     ```
     https://api.telegram.org/bot<8918290193:AAGPnX4EO2CHoVdmUaEThI6clQlgrP0eJ6M>/setWebhook?url=https://<api-id>.execute-api.ap-south-1.amazonaws.com/tourist-assistant
     ```
   - You will see: `{"ok":true,"result":true,"description":"Webhook was set"}`.
   - **That's it!** Open your Telegram bot and send: *"Suggest top places to visit in Pune"* — it will reply instantly!

3. **Or Connect via Make.com**:
   - **Module 1**: **Telegram Bot** -> *Watch Updates* (paste token).
   - **Module 2**: **HTTP** -> *Make a Request* (paste API Gateway URL, method POST, body `{"message": "{{1.message.text}}"}`).
   - **Module 3**: **Telegram Bot** -> *Send a Text Message* (Chat ID: `{{1.message.chat.id}}`, Text: `{{2.data.reply}}`).

---

### 💬 Option 2: WhatsApp Integration

#### Method A: Make.com (As highlighted in Hackathon poster)
1. In Make.com, add **WhatsApp Business Cloud API** or **Twilio** -> *Watch Incoming Messages*.
2. Add **HTTP** -> *Make a request*:
   - **URL**: API Gateway URL (`https://<api-id>.execute-api.../tourist-assistant`)
   - **Method**: `POST`
   - **Headers**: `Content-Type: application/json`
   - **Body**: `{"message": "{{1.message_body}}", "userId": "{{1.sender_phone}}"}`
3. Add **WhatsApp** -> *Send a Text Message*:
   - Recipient: `{{1.sender_phone}}`, Text: `{{2.data.reply}}`
4. Click **Run once** and toggle to **ON**.

#### Method B: Twilio WhatsApp Sandbox (Quick 5-Minute Setup)
1. Go to [Twilio Console](https://console.twilio.com/) > **Messaging** > **Try WhatsApp**.
2. Connect your WhatsApp by sending the sandbox join code.
3. In Twilio Sandbox Settings > **When a message comes in**:
   - Set Webhook URL to: `https://<api-id>.execute-api.../tourist-assistant` (HTTP POST).
4. Send *"Suggest places to visit in Pune"* on WhatsApp!

---

## 🔑 5. API Keys & Free Billing Strategy

| API | Credit Card Needed? | Free Limits | Recommendation |
| :--- | :--- | :--- | :--- |
| **Google Gemini API** | ❌ **NO Credit Card** | 1,500 requests/day, 15 RPM free | **Required**: Get from [aistudio.google.com](https://aistudio.google.com/) |
| **Google Maps Places API** | ⚠️ **Yes (Requires GCP billing)** | $200 free credit monthly (~28,000 requests) | **Optional**: Leave blank to use Hybrid Engine |
| **AWS Free Tier** | ⚠️ Yes (AWS signup) | 1M Lambda calls, 1M API Gateway calls, 25GB DynamoDB | **Required** |

### The Hybrid High-Accuracy Engine
- If you **do not have a Google Maps billing card**, leave `GOOGLE_MAPS_API_KEY` blank!
- `lambda_function.py` automatically combines **Gemini AI Real-World Knowledge** with our **Curated Ground-Truth Database**.
- It provides:
  - Exact ticket prices (Indians vs Foreigners, parking, camera fees)
  - Opening & closing hours
  - Must-try local food recommendations
  - **Universal Google Maps links** (`https://www.google.com/maps/search/?api=1&query=...`) that open directly in the Google Maps navigation app!

---

## 🧪 6. Testing & Demonstrations

### 1. Interactive Browser UI (`index.html`)
- Double-click [`index.html`](./index.html) in your file explorer to open it in Chrome, Edge, or Firefox.
- Paste your API Gateway Invoke URL in the top banner and click **Save URL**.
- Click any quick chip or type:
  - *"What are the timings and entry fee of Sinhagad Fort?"*
  - *"Tell me about Shrimant Dagdusheth Ganpati temple timings and food"*
  - *"Plan a 1-day historical tour in Pune"*
- View the WhatsApp chat simulation and the live Google Maps cards update in real time!

### 2. Testing via Terminal (Python / cURL)
```bash
python lambda_function.py
```
Or test via `curl`:
```bash
curl -X POST https://<api-id>.execute-api.ap-south-1.amazonaws.com/tourist-assistant \
  -H "Content-Type: application/json" \
  -d '{"message": "Suggest top historical places in Pune"}'
```

---

## 📱 7. Sample WhatsApp Output Card

```text
🌟 Top Recommended Places for You:

📍 1. Sinhagad Fort
⭐ Rating: 4.6/5 (38,400 Google reviews)
🕒 Timings: Open daily: 6:00 AM – 6:00 PM
🎟️ Entry Fee: ₹25 per adult, ₹50 vehicle parking
✨ Highlights: Historic hill fortress, Tanaji Malusare memorial, scenic Sahyadri trekking routes
🍲 Nearby Food: Famous Pithla Bhakri, Kanda Bhajji, Thecha & Matka Dahi at hilltop stalls
🗺️ Google Maps: https://maps.google.com/?cid=11306354898135898107
--------------------------------
📍 2. Shaniwar Wada
⭐ Rating: 4.3/5 (54,200 Google reviews)
🕒 Timings: Open daily: 9:30 AM – 5:30 PM
🎟️ Entry Fee: ₹25 for Indians, ₹300 for Foreigners (Sound & Light Show: ₹50 extra)
✨ Highlights: Grand Peshwa palace fortification, Dilli Darwaza, Mughal-Maratha architectural blend
🍲 Nearby Food: Sujata Mastani (Mango Mastani) & Bedekar Tea Stall Misal nearby
🗺️ Google Maps: https://maps.google.com/?cid=2735742398457224254
--------------------------------
💡 Reply with 'Plan 1 day trip' or 'Nearby food' to explore more!
```

---

## 📂 8. Repository Structure

```
Local Tourism Guide/
├── lambda_function.py          # Complete AWS Lambda backend (Python 3.12, zero external pip packages)
├── index.html                  # Standalone UI: WhatsApp Simulator + Google Maps Cards Explorer
├── AWS_STEP_BY_STEP_GUIDE.md   # Step-by-step console guide for DynamoDB, IAM, Lambda, API Gateway
├── .env.example                # Sample environment configuration file
└── README.md                   # Comprehensive project documentation & architecture guide
```

---

## 🏆 9. Hackathon Highlights (Why this project wins)

1. **Fully Serverless**: Zero EC2 instances to manage; scales automatically and costs $0 on AWS Free Tier.
2. **Hybrid Accuracy Engine**: Solves the real-world limitation of Google Maps lacking ticket prices by combining Google Places with Gemini AI grounding.
3. **Multimodal Capabilities**: Supports text, photos (landmark identification via Gemini Vision/Rekognition), and natural voice audio (Amazon Polly).
4. **Zero-Setup Web Demo**: `index.html` requires no node/npm build step, making it ideal for live judges and presentations.
