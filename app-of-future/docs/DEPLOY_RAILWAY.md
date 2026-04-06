# ARIA - Railway Deployment Guide

## Prerequisites
- GitHub account
- Railway account (free at railway.app)

## Step 1: Prepare Your Repository

1. Create a GitHub repository
2. Push your code:
```bash
git init
git add .
git commit -m "Initial ARIA AI Agent"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/aria-ai-agent.git
git push -u origin main
```

## Step 2: Deploy to Railway

1. Go to [Railway](https://railway.app)
2. Click "New Project"
3. Select "Deploy from GitHub repo"
4. Choose your repository

## Step 3: Add Environment Variables

In Railway dashboard, go to Variables tab and add:

| Variable | Value |
|----------|-------|
| `PORT` | 5000 |
| `OPENAI_API_KEY` | sk-... |
| `TWILIO_ACCOUNT_SID` | AC... |
| `TWILIO_AUTH_TOKEN` | ... |
| `TWILIO_PHONE_NUMBER` | +1... |
| `USER_PHONE` | +1... |

## Step 4: Configure Twilio

1. Go to [Twilio Console](https://console.twilio.com)
2. Click your phone number
3. Under Voice & Fax:
   - A call comes in: `https://your-railway-app.railway.app/incoming-call`
4. Under Messaging:
   - A message comes in: `https://your-railway-app.railway.app/incoming-sms`
5. Save

## Step 5: Test

Call your Twilio number - ARIA should answer!

## Troubleshooting

- **No response**: Check Railway logs
- **Twilio error**: Verify webhook URLs
- **AI errors**: Check OpenAI API key

## Cost Estimate

- Railway: $0/month (free tier)
- Twilio: ~$1-5/month
- OpenAI: ~$5-20/month

Total: ~$6-25/month