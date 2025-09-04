import os
import time
import requests
from typing import List, Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

GOOGLE_PLACES_KEY = os.getenv('GOOGLE_PLACES_API_KEY')  # provide this in env
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')  # provide this in env

app = FastAPI(title='AI LeadGen for Marketing Agencies (MVP)')

class SearchReq(BaseModel):
    industry: str
    location: str
    max: int = 25

class Lead(BaseModel):
    id: str
    name: str
    website: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    country: Optional[str] = None
    source: str = "google_places"
    externalId: Optional[str] = None

class OutreachReq(BaseModel):
    tone: str = "casual"
    offer: str
    leads: List[Lead]

# In-memory store (MVP)
LEADS = {}

def google_places_text_search(query: str, location: str, api_key: str, max_results: int = 20):
    """Call Google Places Text Search API. Returns a list of place dicts. Requires API key set as env var."""
    if not api_key:
        return []
    url = 'https://maps.googleapis.com/maps/api/place/textsearch/json'
    params = {'query': f"{query} in {location}", 'key': api_key, 'type': 'establishment'}
    results = []
    next_page_token = None
    while True and len(results) < max_results:
        if next_page_token:
            params['pagetoken'] = next_page_token
            # Google recommends a short delay before using next_page_token
            time.sleep(2)
        resp = requests.get(url, params=params, timeout=15)
        if resp.status_code != 200:
            break
        data = resp.json()
        results.extend(data.get('results', []))
        next_page_token = data.get('next_page_token')
        if not next_page_token:
            break
        if len(results) >= max_results:
            break
    return results[:max_results]

def fetch_place_details(place_id: str, api_key: str):
    if not api_key:
        return {}
    url = 'https://maps.googleapis.com/maps/api/place/details/json'
    params = {'place_id': place_id, 'key': api_key, 'fields': 'name,formatted_phone_number,website,formatted_address'}
    r = requests.get(url, params=params, timeout=10)
    if r.status_code != 200:
        return {}
    return r.json().get('result', {})

def openai_generate_outreach(lead: dict, offer: str, tone: str, api_key: str):
    """Call OpenAI Chat Completions (or completion) - this is a simple wrapper using the HTTP API.
       The user should set OPENAI_API_KEY in env. The exact API path may need updating if OpenAI changes endpoints.
    """
    if not api_key:
        # fallback: return a simple templated message
        name = lead.get('name') or 'there'
        subj = f"Quick idea to grow {name}'s customers"
        body = f"Hi {name},\n\nI help businesses like yours get more customers via targeted ads and content. I can put together a short plan for {offer}. Interested?\n\nCheers"
        linkedin = f"Hi {name} — quick idea to boost your marketing. Can I share?"
        return {'emailSubject': subj, 'emailBody': body, 'linkedinMsg': linkedin}
    # Use Chat Completions API (gpt-4 or gpt-3.5)
    headers = {'Authorization': f'Bearer {api_key}', 'Content-Type': 'application/json'}
    system = (
        "You are a concise B2B outreach copywriter. Keep emails under 120 words, 2 short paragraphs max, include one clear CTA."
    )
    prompt = (
        f"Lead: {lead.get('name')} -- website: {lead.get('website')} -- city: {lead.get('city')}.\n"
        f"Offer: {offer}.\n"
        f"Tone: {tone}.\n"
        "Return JSON with keys: emailSubject, emailBody, linkedinMsg."
    )
    payload = {
        "model": "gpt-4o-mini",  # you can change to gpt-4 or gpt-3.5 for cost
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.7,
        "max_tokens": 500
    }
    # Attempt Chat Completions endpoint (OpenAI may change endpoints in future)
    try:
        resp = requests.post('https://api.openai.com/v1/chat/completions', headers=headers, json=payload, timeout=20)
        if resp.status_code != 200:
            return {}
        data = resp.json()
        text = data['choices'][0]['message']['content']
        # Try to parse a JSON object from the model output; fallback to plain templates
        import re, json as _json
        m = re.search(r'\{.*\}', text, re.S)
        if m:
            try:
                parsed = _json.loads(m.group(0))
                return parsed
            except Exception:
                pass
        # fallback: use whole text as body
        return {'emailSubject': f"Quick idea for {lead.get('name')}", 'emailBody': text, 'linkedinMsg': text[:200]}
    except Exception:
        return {}

@app.post('/api/leads/search')
def search_leads(req: SearchReq):
    """Search leads using Google Places Text Search. Returns normalized leads."""
    q = req.industry
    loc = req.location
    max_r = min(req.max, 50)
    places = google_places_text_search(q, loc, GOOGLE_PLACES_KEY, max_results=max_r)
    leads = []
    for i, p in enumerate(places):
        place_id = p.get('place_id')
        details = fetch_place_details(place_id, GOOGLE_PLACES_KEY) if place_id else {}
        lead = {
            'id': f"lead_{i+1}",
            'name': details.get('name') or p.get('name'),
            'website': details.get('website') or p.get('website'),
            'phone': details.get('formatted_phone_number') or p.get('formatted_phone_number'),
            'address': details.get('formatted_address') or p.get('formatted_address'),
            'city': req.location,
            'country': None,
            'source': 'google_places',
            'externalId': place_id
        }
        LEADS[lead['id']] = lead
        leads.append(lead)
    # If Google not configured or returned nothing, provide a few dummy leads for demo
    if not leads:
        demo = [{'id': 'lead_1', 'name': 'Demo Marketing Co', 'website': 'https://example.com', 'phone': '', 'address': '', 'city': req.location, 'source':'demo'}]
        LEADS.update({d['id']: d for d in demo})
        leads = demo
    return {'jobId': f'job_{int(time.time())}', 'leads': leads}

@app.post('/api/outreach/generate')
def gen_outreach(req: OutreachReq):
    items = []
    for lead in req.leads:
        lead_dict = lead.dict()
        ai = openai_generate_outreach(lead_dict, req.offer, req.tone, OPENAI_API_KEY)
        if not ai:
            ai = {'emailSubject': f"Quick idea for {lead.name}", 'emailBody': f"Hi {lead.name} — we help with {req.offer}. Interested?", 'linkedinMsg': f"Hi {lead.name} — quick marketing idea."}
        items.append({'leadId': lead.id, **ai})
    return {'items': items}

@app.get('/')
def root():
    return {'ok': True, 'message': 'AI LeadGen API (MVP)'}
