# VULMS Update Bot — Setup Guide

Ye bot har X minute VULMS check karta hai aur naya Quiz/GDB/Assignment/Announcement
milte hi WhatsApp par message bhej deta hai.

## Step 1: WhatsApp ke liye CallMeBot setup (5 min, free)

1. Apne phone se is number ko WhatsApp contact mai save karein: **+34 644 59 71 33**
2. Us number ko WhatsApp par ye exact message bhejein:
   ```
   I allow callmebot to send me messages
   ```
3. Aapko reply mai ek **API key** milegi (jaise `123456`). Save kar lein.
4. Apna phone number bina `+` aur bina leading `00` ke likhein — jaise Pakistan number
   `0300-1234567` hoga: `923001234567`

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
   | `CALLMEBOT_PHONE` | Step 1 se (jaise 923001234567) |
   | `CALLMEBOT_APIKEY` | Step 1 se |

7. **Create Cron Job** par click karein

Bas! Ab bot har 20 min VULMS check karega aur naya kuch milte hi WhatsApp
message aa jayega.

## Note

- Pehli run par koi message nahi aayega (kyunki koi "purana state" save nahi
  hai) — bas baseline set hoga. Dusri run se aage jo bhi naya hoga, uska
  alert milega.
- Agar VULMS ne apna page design change kar diya (badge IDs waghera), to
  `parse_course_state` function mai update karna parega.
- CallMeBot free hai lekin thoda rate-limited hai (roughly 1 msg per few
  seconds) — is use-case ke liye kaafi hai.