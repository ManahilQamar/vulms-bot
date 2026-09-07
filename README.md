# VULMS Update Bot — Setup Guide

Ye bot har X minute VULMS check karta hai aur naya Quiz/GDB/Assignment/Announcement
milte hi WhatsApp par message bhej deta hai.

## Step 1: WhatsApp ke liye Meta WhatsApp Cloud API setup

Ye official Meta (Facebook) ka WhatsApp Business Platform hai. Setup thoda
lamba hai (ek dafa ka kaam) lekin bohat reliable hai.

1. https://developers.facebook.com par app banayein, use case:
   "Connect with customers through WhatsApp"
2. WhatsApp → "Test the API" se apna test number aur apna WhatsApp number
   verify karein
3. Business Settings → Payment methods mai card add karein (verification
   ke liye, charge nahi hota is scale par)
4. WhatsApp Manager → Message templates mai ek template banayein:
   - Name: `vulms_update`
   - Category: Utility (ya Marketing agar Utility reject ho)
   - Body: `Aapke VULMS account mai activity update: {{1}}. Login kar ke check kar lein.`
   - Approval hone ka wait karein (status "Active" hote hi ready hai)
5. Business Settings → System Users mai ek permanent token banayein
   (System User → Add Assets → App ko Full access do → Generate New Token,
   expiry: "Never", permissions: `whatsapp_business_messaging` aur
   `whatsapp_business_management`)

In cheezon ko note kar lein:
- **Access Token** (System User se, permanent)
- **Phone Number ID** (test number ka, jaise `1112385965300629`)
- **Recipient number** (apna WhatsApp number, bina `+` ke, jaise `923135153296`)
- **Template name**: `vulms_update`
- **Template language code**: template list mai jo language dikh raha hai
  usko dekh kar confirm karein (`en` ya `en_US`) — Message Templates page
  par template par click karke exact code dikh jata hai

## Step 2: Upstash Redis setup (free, state store ke liye)

1. https://upstash.com par free account banayein
2. "Create Database" → koi bhi region choose karein
3. Database open karke **REST API** section mai:
   - `UPSTASH_REDIS_REST_URL`
   - `UPSTASH_REDIS_REST_TOKEN`
   
   Ye dono copy kar lein.

## Step 3: GitHub par code push karein

Is folder (`vulms_bot`) ko apne GitHub account (ManahilQamar) par ek naya
repo bana kar push kar dein, jaise aapne VU Study App ke liye kiya tha.

```bash
cd vulms_bot
git init
git add .
git commit -m "VULMS update bot"
git branch -M main
git remote add origin https://github.com/ManahilQamar/vulms-bot.git
git push -u origin main
```

## Step 4: Render par Cron Job banayein

1. https://render.com par login/signup karein
2. **New → Cron Job**
3. Apna GitHub repo connect karein
4. **Environment: Docker** select karein (Dockerfile khud detect ho jayega)
5. **Schedule**: har 20 min ke liye `*/20 * * * *` likhein
6. **Environment Variables** mai ye sab add karein:

   | Key | Value |
   |---|---|
   | `VU_STUDENT_ID` | Aapki VU Student ID (jaise BC260218892) |
   | `VU_PASSWORD` | Aapka VULMS password |
   | `UPSTASH_REDIS_REST_URL` | Step 2 se |
   | `UPSTASH_REDIS_REST_TOKEN` | Step 2 se |
   | `WA_ACCESS_TOKEN` | Step 1 se (permanent System User token) |
   | `WA_PHONE_NUMBER_ID` | Step 1 se (jaise 1112385965300629) |
   | `WA_RECIPIENT_NUMBER` | Apna WhatsApp number bina + (jaise 923135153296) |
   | `WA_TEMPLATE_NAME` | `vulms_update` |
   | `WA_TEMPLATE_LANG` | Template ka language code (jaise `en`) |

7. **Create Cron Job** par click karein

Bas! Ab bot har 20 min VULMS check karega aur naya kuch milte hi WhatsApp
message aa jayega.

## Note

- Pehli run par koi message nahi aayega (kyunki koi "purana state" save nahi
  hai) — bas baseline set hoga. Dusri run se aage jo bhi naya hoga, uska
  alert milega.
- Agar VULMS ne apna page design change kar diya (badge IDs waghera), to
  `parse_course_state` function mai update karna parega.
- Meta free tier mai 1000 conversations/month free hain — is use-case
  (khud ko din mai 1-2 messages) ke liye ye kabhi cross nahi hoga.
- Agar naya dost/family member ko bhi notification chahiye, unka number
  bhi WhatsApp Manager → Test the API mai "To" list mai verify kar ke
  add karna hoga, aur bot mai ek aur `WA_RECIPIENT_NUMBER` support add
  karna hoga (abhi ek hi recipient ke liye bana hai).