import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from fastapi import FastAPI, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import random
import asyncio
import os
import json
import uvicorn
import requests
import re
from duckduckgo_search import DDGS
from urllib.parse import urlparse

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

system_status = {
    "is_running": False,
    "stop_requested": False,
    "logs": [],
    "results": []
}

class CampaignData(BaseModel):
    niche: str
    location: str
    emailCount: int

SENT_EMAILS_FILE = "sent_emails.json"

def load_sent_emails():
    if os.path.exists(SENT_EMAILS_FILE):
        with open(SENT_EMAILS_FILE, "r") as f:
            try:
                return json.load(f)
            except:
                return []
    return []

def save_sent_email(email):
    emails = load_sent_emails()
    if email not in emails:
        emails.append(email)
        with open(SENT_EMAILS_FILE, "w") as f:
            json.dump(emails, f)

def generate_dynamic_body(company_name):
    greetings = [f"Hi {company_name} Team,", f"Hello {company_name},", f"Greetings to the team at {company_name},"]
    openings = ["I was browsing online and noticed your business.", "I recently came across your website and was really impressed."]
    pitches = ["I specialize in creating high-converting websites. You can check out our recent premium projects.", "We help businesses upgrade their digital presence with modern web designs."]
    call_to_actions = ["Would you be open to a quick 2-minute chat?", "Can we schedule a brief call to discuss how we can help?"]
    sign_offs = ["Best regards,", "Cheers,", "Sincerely,"]

    body = f"{random.choice(greetings)}\n\n{random.choice(openings)} {random.choice(pitches)}\n\n{random.choice(call_to_actions)}\n\n{random.choice(sign_offs)}\nRavindu Lakshan\nDigital Nexa"
    return body

def send_pitch_email(target_email, company_name):
    # 🔴 මෙතන ඔයාගේ විස්තර දාන්න 🔴
    sender_email = "templatesnexgen@gmail.com"
    sender_password = "rknr gcrf jzbh rlqn" 
    
    subject = random.choice([f"Question regarding {company_name}", f"Digital upgrade for {company_name}"])
    body = generate_dynamic_body(company_name)

    msg = MIMEMultipart()
    msg['From'] = sender_email
    msg['To'] = target_email
    msg['Subject'] = subject
    msg.attach(MIMEText(body, 'plain'))

    try:
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(sender_email, sender_password)
        server.send_message(msg)
        server.quit()
        return True
    except Exception as e:
        return False

def get_company_name(url):
    domain = urlparse(url).netloc
    name = domain.replace('www.', '').split('.')[0]
    return name.capitalize()

def find_emails_from_url(url):
    try:
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
        response = requests.get(url, timeout=10, headers=headers)
        emails = set(re.findall(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+", response.text))
        
        valid_emails = []
        for email in emails:
            if not email.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.css', '.js')):
                if "wix" not in email and "sentry" not in email:
                    valid_emails.append(email)
        
        return valid_emails[0] if valid_emails else None
    except Exception:
        return None

async def run_email_campaign(niche, location, email_count):
    system_status["is_running"] = True
    system_status["stop_requested"] = False
    system_status["logs"] = [f"🚀 Starting Auto-Scraper for: {niche} in {location}"]
    system_status["results"] = []

    already_sent_list = load_sent_emails()
    sent_count = 0 
    
    query = f"{niche} in {location} official website"
    system_status["logs"].append(f"🔍 Searching DuckDuckGo for: '{query}'...")
    
    search_results = []
    try:
        # 🔴 Google වෙනුවට DuckDuckGo භාවිතය
        with DDGS() as ddgs:
            results = ddgs.text(query, max_results=20)
            if results:
                for r in results:
                    search_results.append(r['href'])
    except Exception as e:
        system_status["logs"].append(f"❌ Search Error. DuckDuckGo might be busy. Try again.")
        system_status["is_running"] = False
        return

    for url in search_results:
        if system_status["stop_requested"]:
            system_status["logs"].append("🛑 Campaign stopped by user.")
            break

        if sent_count >= email_count:
            system_status["logs"].append(f"🎯 Target of {email_count} emails successfully reached!")
            break
            
        if any(directory in url for directory in ['facebook', 'instagram', 'tripadvisor', 'booking.com', 'agoda.com', 'yelp', 'linkedin']):
            continue

        company_name = get_company_name(url)
        system_status["logs"].append(f"🌐 Scanning website: {company_name}...")
        
        found_email = find_emails_from_url(url)

        if not found_email:
            system_status["logs"].append(f"⚠️ No email found on {company_name}. Moving to next...")
            continue
            
        if found_email in already_sent_list:
            system_status["logs"].append(f"⏭️ Skipped: {company_name} ({found_email}) - Already emailed.")
            continue 
            
        system_status["logs"].append(f"✅ Found Email: {found_email}. Sending pitch...")
        
        success = send_pitch_email(found_email, company_name)
        
        if success:
            save_sent_email(found_email)
            already_sent_list.append(found_email)
            status_text = "Sent"
            sent_count += 1 
        else:
            status_text = "Failed"

        system_status["results"].append({"company": company_name, "email": found_email, "status": status_text})
        
        if sent_count < email_count:
            if system_status["stop_requested"]:
                break
            
            sleep_time = random.randint(180, 400)
            minutes = sleep_time // 60
            system_status["logs"].append(f"⏳ Waiting {minutes} minutes before next scrape to avoid blocks...")
            
            for _ in range(sleep_time):
                if system_status["stop_requested"]:
                    break
                await asyncio.sleep(1)

    if not system_status["stop_requested"] and sent_count < email_count:
         system_status["logs"].append("🏁 Search finished. Ran out of websites before reaching the target.")
         
    if not system_status["stop_requested"] and sent_count >= email_count:
        system_status["logs"].append("🎉 All emails sent successfully! Campaign finished.")
        
    system_status["is_running"] = False

@app.post("/start-assistant")
async def start_task(data: CampaignData, background_tasks: BackgroundTasks):
    if system_status["is_running"]:
        return {"status": "error", "message": "Already running!"}
        
    background_tasks.add_task(run_email_campaign, data.niche, data.location, data.emailCount)
    return {"status": "success"}

@app.post("/stop-assistant")
async def stop_task():
    system_status["stop_requested"] = True
    return {"status": "stopped"}

@app.get("/status")
def get_status():
    return system_status

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8080)