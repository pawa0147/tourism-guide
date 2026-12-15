# 🧭 Local Tourism Guide - Complete AWS Setup Guide

This guide walks you through setting up every AWS service, API key, and WhatsApp integration manually step-by-step.

---

## 📋 Overview of What We Are Setting Up

1. **Google Cloud Console**: Google Places API (New) key (ratings, timings, photos, maps link).
2. **Google AI Studio**: Gemini API key (entry fees, local food, itineraries, multi-language).
3. **AWS DynamoDB**: Table to store tourist queries, history, and analytics.
4. **AWS IAM**: Role with Lambda execution, DynamoDB, and Polly permissions.
5. **AWS Lambda**: Serverless Python backend running `lambda_function.py`.
6. **Amazon API Gateway**: REST/HTTP API endpoint connecting WhatsApp & Web to Lambda.
7. **WhatsApp Integration**: Make.com or Twilio WhatsApp Sandbox.

---

## Step 1: Get Your API Keys

### A. Google Gemini API Key (100% Free - NO Credit Card Required!)
1. Go to [Google AI Studio](https://aistudio.google.com/).
2. Sign in with your Google account.
3. Click **Get API key** > **Create API key in new project**.
4. Copy your key: `AIzaSy...`
> **Important:** This provides free AI reasoning, search grounding, ticket prices, timings, and WhatsApp formatting for up to 1,500 requests/day without needing any credit card.

### B. Google Maps Places API Key (Optional)
> 💡 *Note: Google Maps requires linking a billing account to activate API keys (even though they provide a $200 free monthly credit). If you do NOT want to link a card, you can leave `GOOGLE_MAPS_API_KEY` blank! The backend automatically uses the Hybrid Gemini Grounding Engine + Verified Knowledge Base.*
1. If you wish to enable Google Maps: Go to [Google Cloud Console](https://console.cloud.google.com/).
2. Create a project > Enable **Places API (New)**.
3. Under Credentials, create an API Key and copy it.


---

## Step 2: Create AWS DynamoDB Table

1. Open the [AWS Management Console](https://console.aws.amazon.com/).
2. Select your preferred Region (e.g., **Asia Pacific (Mumbai) `ap-south-1`** or **US East (N. Virginia) `us-east-1`**).
3. Search for **DynamoDB** in the search bar.
4. Click **Create table**:
   - **Table name**: `TouristQueries`
   - **Partition key**: `query_id` (Type: **String**)
   - **Table class**: Standard
   - **Capacity mode**: **On-demand** (Free tier friendly, pay only for what you use)
5. Click **Create table**.

---

## Step 3: Create AWS IAM Role for Lambda

1. In AWS Console, search for **IAM** > click **Roles** > **Create role**.
2. **Trusted entity type**: Select **AWS service**.
3. **Use case**: Select **Lambda**, then click **Next**.
4. In **Add permissions**, search and check the boxes for:
   - `AWSLambdaBasicExecutionRole` (writes logs to CloudWatch)
   - `AmazonDynamoDBFullAccess` (allows reading and writing queries to DynamoDB)
   - `AmazonPollyReadOnlyAccess` (allows text-to-speech voice generation)
   - `AmazonRekognitionReadOnlyAccess` (optional for photo landmark detection)
5. Click **Next**.
6. **Role name**: `LocalTourismGuideLambdaRole`.
7. Click **Create role**.

---

## Step 4: Create & Configure AWS Lambda Function

1. Search for **Lambda** in the AWS Console.
2. Click **Create function**:
   - Select **Author from scratch**
   - **Function name**: `LocalTourismGuideBackend`
   - **Runtime**: **Python 3.12** (or Python 3.11)
   - **Architecture**: `x86_64`
   - Under **Change default execution role**:
     - Select **Use an existing role**
     - Choose `LocalTourismGuideLambdaRole` (created in Step 3)
3. Click **Create function**.

### Configure Code:
4. Under the **Code** tab, open `lambda_function.py` in the built-in editor.
5. Replace the entire code with the contents of [`lambda_function.py`](./lambda_function.py).
6. Click **Deploy**.

### Configure General Settings (Timeout):
7. Go to **Configuration** tab > **General configuration** > click **Edit**.
8. Set **Timeout**: **0 min 30 sec** (Places API and Gemini calls need 2–5 seconds).
9. Set **Memory**: **256 MB**.
10. Click **Save**.

### Configure Environment Variables:
11. In the **Configuration** tab, select **Environment variables** > click **Edit** > **Add environment variable**:
    - `GEMINI_API_KEY`: *(paste your Gemini API key)*
    - `DYNAMODB_TABLE_NAME`: `TouristQueries`
    - `GOOGLE_MAPS_API_KEY`: *(optional, if you have one)*
    *(Note: Do NOT add `AWS_REGION` here because AWS Lambda reserves and sets it automatically!)*
12. Click **Save**.

---

## Step 5: Create Amazon API Gateway (Connect to Lambda)

1. Search for **API Gateway** in the AWS Console.
2. Under **HTTP API** (fastest and simplest), click **Build**:
   - **API name**: `TourismGuideAPI`
3. Click **Next** to Configure routes:
   - Method: **ANY** (or `POST`)
   - Resource path: `/tourist-assistant`
   - Integration: Select **Lambda**, then select `LocalTourismGuideBackend`
4. Click **Next**, keep default stage (`$default` with Auto-deploy), then click **Create**.
5. Enable CORS:
   - In API Gateway left menu, click **CORS**.
   - Click **Configure**:
     - **Access-Control-Allow-Origin**: `*`
     - **Access-Control-Allow-Methods**: `GET`, `POST`, `OPTIONS`
     - **Access-Control-Allow-Headers**: `*`
   - Click **Save**.
6. Copy your **Invoke URL**:
   - Example: `https://xxxxxx.execute-api.ap-south-1.amazonaws.com/tourist-assistant`

---

## Step 6: Connect Chat Interface (Telegram or WhatsApp)

### 🌟 Option 1: Telegram Bot (Recommended - Zero Setup Hassle, Takes 2 Mins)
1. **Get Bot Token**:
   - Open Telegram, search `@BotFather`, send `/newbot`, name your bot.
   - Copy the bot token (e.g. `7123456789:AAH...`).
2. **Direct Connection**:
   - In AWS Lambda > **Configuration** > **Environment variables**: Add `TELEGRAM_BOT_TOKEN`.
   - Open this URL in your web browser:
     ```
     https://api.telegram.org/bot<YOUR_TOKEN>/setWebhook?url=https://<api-id>.execute-api.ap-south-1.amazonaws.com/tourist-assistant
     ```
   - Done! You can now chat directly with your bot on Telegram.
3. **Or via Make.com**:
   - Module 1: **Telegram Bot** -> *Watch Updates*.
   - Module 2: **HTTP** -> *Make a request* (API Gateway URL).
   - Module 3: **Telegram Bot** -> *Send a text message*.

---

### 💬 Option 2: WhatsApp Integration

#### Method A: Using Make.com (As shown in your poster)
1. Sign up on [Make.com](https://www.make.com/).
2. Create a new scenario:
   - **Trigger**: WhatsApp Business / LeminAI / Twilio module -> **Watch Incoming Messages**.
   - **Action**: **HTTP Make a Request** module:
     - **URL**: Your API Gateway Invoke URL (`https://.../tourist-assistant`)
     - **Method**: `POST`
     - **Headers**: `Content-Type: application/json`
     - **Body**:
       ```json
       {
         "message": "{{1.message_body}}",
         "userId": "{{1.sender_phone}}"
       }
       ```
   - **Response**: WhatsApp module -> **Send Text Message**:
     - Recipient: `{{1.sender_phone}}`
     - Text: `{{2.data.reply}}`
3. Turn on the Make.com scenario!

#### Method B: Using Twilio WhatsApp Sandbox (Quickest WhatsApp Setup)
1. Go to [Twilio Console](https://console.twilio.com/) > **Messaging** > **Try WhatsApp**.
2. Under Sandbox Settings:
   - **WHEN A MESSAGE COMES IN**: Set Webhook URL to your API Gateway Invoke URL (HTTP POST).
3. Save. Users send a message to the Twilio number, and Lambda automatically responds!

---

## Step 7: Testing Your Project

### 1. Test via Browser UI (`index.html`)
- Simply double-click [`index.html`](./index.html) in your workspace to open it in Chrome / Edge.
- Paste your API Gateway Invoke URL in the top input box and click **Save URL**.
- Click any quick chip or type: *"What are the timings and entry fee of Sinhagad Fort?"*
- You will see the WhatsApp chat simulation and the live Google Maps cards update in real time!

### 2. Test Lambda directly in AWS Console
- In the Lambda Console, click the **Test** tab.
- Set Event JSON:
  ```json
  {
    "body": "{\"message\": \"Suggest historical places in Pune with timings and entry fees\"}"
  }
  ```
- Click **Test**. You should receive `statusCode: 200` with the formatted response!
