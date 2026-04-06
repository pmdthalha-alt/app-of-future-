# Complete Setup Guide - ARIA AI Phone Agent

## Step 1: Get OpenAI API Key (Required)

1. Go to: https://platform.openai.com
2. Click "Sign Up" or "Log In"
3. Click your profile → API Keys
4. Click "Create new secret key"
5. Copy the key (starts with `sk-`)
6. **You'll need this later**

Cost: ~$5-10/month (pay as you go)

---

## Step 2: Get Twilio Account (Required for phone calls)

1. Go to: https://twilio.com
2. Click "Sign Up"
3. Create account with your email
4. **Buy a phone number** (~$1/month):
   - Go to Phone Numbers → Buy a Number
   - Search for any available number
   - Click Buy ($1/month)
5. **Get your credentials**:
   - Account SID (starts with AC...)
   - Auth Token
   - Phone Number you bought

Cost: ~$1-5/month

---

## Step 3: Deploy to Vercel (Easy, Free)

1. **Push code to GitHub**:
   - Go to: https://github.com/new
   - Create new repo named "aria-ai-agent"
   - Push your code:
   ```bash
   git init
   git add .
   git commit -m "Initial ARIA"
   git branch -M main
   git remote add origin https://github.com/YOUR_USERNAME/aria-ai-agent.git
   git push -u origin main
   ```

2. **Deploy to Vercel**:
   - Go to: https://vercel.com
   - Click "Add New Project"
   - Import your GitHub repo
   - Click "Deploy"

---

## Step 4: Add API Keys in Vercel

After deployment, in your Vercel project:
1. Click "Settings" → "Environment Variables"
2. Add these variables:

| Name | Value |
|------|-------|
| OPENAI_API_KEY | `sk-...` (from Step 1) |
| TWILIO_ACCOUNT_SID | `AC...` (from Step 2) |
| TWILIO_AUTH_TOKEN | `...` (from Step 2) |
| TWILIO_PHONE_NUMBER | `+1...` (your Twilio number) |
| USER_PHONE | `+1...` (your real phone number) |

3. Click "Save"
4. Go to "Deployments" → Redeploy

---

## Step 5: Connect Twilio to Vercel

1. Go to: https://console.twilio.com
2. Click your phone number
3. Under **Voice & Fax**:
   - "A call comes in" → Paste: `https://your-vercel-url.vercel.app/incoming-call`
4. Under **Messaging**:
   - "A message comes in" → Paste: `https://your-vercel-url.vercel.app/incoming-sms`
5. Click Save

---

## Step 6: Test It!

1. **Call your Twilio number** - AI should answer
2. **Text your Twilio number** - AI should reply
3. **Open dashboard**: `https://your-vercel-url.vercel.app`

---

## What Each API Key Does

| Key | Purpose |
|-----|---------|
| OPENAI_API_KEY | AI brain - understands & responds to calls/messages |
| TWILIO_ACCOUNT_SID | Connects your phone number |
| TWILIO_AUTH_TOKEN | Authenticate with Twilio |
| TWILIO_PHONE_NUMBER | Your virtual phone number |
| USER_PHONE | Your real phone - where you get notifications |

---

## Troubleshooting

**"Server Error" on Vercel:**
- Check environment variables are set correctly
- Redeploy after adding keys

**"Twilio not working":**
- Verify webhook URLs are correct
- Make sure URLs are HTTPS (not HTTP)

**No response from AI:**
- Check OpenAI API key is correct
- Check you have credits in OpenAI account

---

## Need Help?

- OpenAI: https://help.openai.com
- Twilio: https://help.twilio.com
- Vercel: https://vercel.com/docs