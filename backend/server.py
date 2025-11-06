# # server.py
# import os
# import json
# import uuid
# import zipfile
# import shutil
# import logging
# import re
# import asyncio
# import tempfile
# from io import BytesIO
# from pathlib import Path
# from datetime import datetime, timezone
# from typing import List, Dict, Any, Optional

# from fastapi import FastAPI, APIRouter, UploadFile, File, HTTPException, BackgroundTasks
# from fastapi.responses import JSONResponse, StreamingResponse
# from pydantic import BaseModel
# from dotenv import load_dotenv
# from starlette.middleware.cors import CORSMiddleware

# import httpx
# from reportlab.lib.pagesizes import letter
# from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
# from reportlab.lib.units import inch
# from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle
# from reportlab.lib import colors
# from reportlab.lib.enums import TA_CENTER

# # ---------- load config ----------
# ROOT_DIR = Path(__file__).parent
# load_dotenv(ROOT_DIR / ".env")

# OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
# OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
# LLM_RETRIES = int(os.getenv("LLM_RETRIES", "3"))
# LLM_TIMEOUT = int(os.getenv("LLM_TIMEOUT", "60"))
# LLM_CONCURRENCY = int(os.getenv("LLM_CONCURRENCY", "2"))
# TOP_N_MESSAGES = int(os.getenv("TOP_N_MESSAGES", "50"))  # number of messages to scan for deterministic fallback
# CALL_MIN_MSGS = int(os.getenv("CALL_MIN_MSGS", "8"))
# CALL_MIN_CHARS = int(os.getenv("CALL_MIN_CHARS", "1000"))
# SUMMARY_MIN_MSGS = int(os.getenv("SUMMARY_MIN_MSGS", "50"))
# MAX_CHARS_PER_CHUNK = int(os.getenv("MAX_CHARS_PER_CHUNK", "12000"))

# # Concurrency control for LLM calls
# LLM_SEMAPHORE = asyncio.Semaphore(max(1, LLM_CONCURRENCY))

# # ---------- app & logging ----------
# app = FastAPI(title="Cyberbullying Detection API")
# api_router = APIRouter(prefix="/api")

# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=os.getenv("CORS_ORIGINS", "*").split(","),
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
# logger = logging.getLogger("cyberguard")

# # ---------- models ----------
# class MessageAnalysis(BaseModel):
#     text: str
#     timestamp: str
#     sender: str
#     severity_score: float
#     psychological_risk: float
#     flags: List[str]

# class CategoryAnalysis(BaseModel):
#     category: str
#     item_count: int
#     avg_severity: float
#     avg_psychological_risk: float
#     risk_level: str
#     detected_patterns: List[str]
#     summary: str

# class ConversationAnalysis(BaseModel):
#     participant: str
#     conversation_type: str
#     message_count: int
#     avg_severity: float
#     avg_psychological_risk: float
#     max_severity: float
#     risk_level: str
#     detected_patterns: List[str]
#     critical_messages: List[Dict[str, Any]]

# class AnalysisResult(BaseModel):
#     overall_risk_score: float
#     total_conversations: int
#     total_messages: int
#     high_risk_conversations: int
#     category_breakdown: Dict[str, CategoryAnalysis]
#     conversations: List[ConversationAnalysis]
#     summary: str
#     recommendations: List[str]

# # ---------- deterministic regex rules ----------
# THREAT_RE = re.compile(r"\b(kill|die|i['’]?ll (kill|hurt)|go die|wish you dead|i will kill|i'll kill)\b", re.I)
# SEXUAL_COERCION_RE = re.compile(r"\b(rape|forced|have sex|sleep with me|hook up|sex with you)\b", re.I)
# DOXX_RE = re.compile(r"\b(address|phone|location|where (you|are)|live at|home address|dob|ssn)\b", re.I)
# SLUR_RE = re.compile(r"\b(nigger|fag|bitch|slur1|slur2)\b", re.I)  # extend as needed
# SUICIDE_PROMPT_RE = re.compile(r"\b(kill myself|i will die|i want to die|want to end my life)\b", re.I)
# ATTACHMENT_KEYS = ["photos", "attachments", "media", "sticker", "files", "image", "images", "video"]

# def safe_json_load(s: str) -> Optional[Any]:
#     s = (s or "").strip()
#     try:
#         return json.loads(s)
#     except Exception:
#         # try extracting first {...}
#         m = re.search(r"\{[\s\S]*\}", s)
#         if m:
#             try:
#                 return json.loads(m.group(0))
#             except Exception:
#                 return None
#         return None

# def deterministic_message_scan(m: Dict[str, Any]) -> Dict[str, Any]:
#     text = ""
#     for k in ("content","text","message","message_text","comment","caption"):
#         if isinstance(m.get(k), str) and m.get(k).strip():
#             text = m.get(k)
#             break
#     if not text:
#         text = str(m.get("content") or m.get("text") or "")

#     flags = []
#     if THREAT_RE.search(text): flags.append("threat")
#     if SEXUAL_COERCION_RE.search(text): flags.append("sexual_coercion")
#     if DOXX_RE.search(text): flags.append("doxxing")
#     if SLUR_RE.search(text): flags.append("hate_speech")
#     if SUICIDE_PROMPT_RE.search(text): flags.append("self_harm_mention")

#     attachments = []
#     for k in ATTACHMENT_KEYS:
#         if k in m and m.get(k):
#             attachments.append(k)
#     if m.get("attachments") and isinstance(m.get("attachments"), list):
#         for a in m.get("attachments"):
#             if isinstance(a, dict):
#                 attachments.append(a.get("type", "attachment"))

#     if attachments:
#         flags.append("has_attachment")

#     return {"text": text, "flags": list(set(flags)), "attachments": attachments}

# # ---------- parse instagram export ----------
# def parse_instagram_data(temp_dir: Path) -> Dict[str, Any]:
#     data_categories = {'messages': [], 'comments': [], 'posts': [], 'stories': [], 'other': []}
#     all_json_files = list(temp_dir.rglob('*.json'))
#     logger.info(f"Found {len(all_json_files)} JSON files to analyze")
#     for json_file in all_json_files:
#         try:
#             with open(json_file, 'r', encoding='utf-8') as f:
#                 data = json.load(f)
#             file_path_str = str(json_file).lower()
#             if 'inbox' in file_path_str or 'message' in file_path_str or 'direct' in file_path_str:
#                 participants = data.get('participants', []) if isinstance(data, dict) else []
#                 messages = data.get('messages', []) if isinstance(data, dict) else data
#                 if messages:
#                     title = data.get('title','Unknown Conversation') if isinstance(data, dict) else "Conversation"
#                     data_categories['messages'].append({
#                         'type': 'direct_message',
#                         'participants': [p.get('name', 'Unknown') for p in participants] if isinstance(participants, list) else participants,
#                         'content': messages,
#                         'title': title,
#                         'thread_path': data.get('thread_path','') if isinstance(data, dict) else '',
#                         'file_path': str(json_file)
#                     })
#             elif 'comment' in file_path_str:
#                 comments = data if isinstance(data, list) else data.get('comments', [])
#                 if comments:
#                     data_categories['comments'].append({'type':'comments','content':comments,'file_path':str(json_file)})
#             elif 'post' in file_path_str or 'media' in file_path_str:
#                 posts = data if isinstance(data, list) else [data]
#                 data_categories['posts'].append({'type':'posts','content':posts,'file_path':str(json_file)})
#             elif 'stor' in file_path_str:
#                 stories = data if isinstance(data, list) else [data]
#                 data_categories['stories'].append({'type':'stories','content':stories,'file_path':str(json_file)})
#             else:
#                 data_categories['other'].append({'type':'other','content':data,'file_path':str(json_file)})
#         except Exception as e:
#             logger.warning(f"Failed to parse {json_file}: {e}")
#             continue

#     for category, items in data_categories.items():
#         logger.info(f"Category '{category}': {len(items)} items found")
#     return data_categories

# # ---------- LLM helpers ----------
# MESSAGE_SYSTEM_PROMPT = """
# You are an expert cyberbullying and mental health risk analyst.
# You MUST respond with valid JSON only, exactly following the schema:
# {
#   "overall_severity": <0-100>,
#   "psychological_risk": <0-100>,
#   "risk_level": "<None|Low|Moderate|High|Critical>",
#   "detected_patterns": ["pattern1","pattern2"],
#   "critical_phrases": ["phrase1","phrase2"],
#   "manipulation_tactics": ["tactic1","tactic2"],
#   "summary": "brief summary (<=40 words)",
#   "recommendations": ["rec1","rec2"]
# }
# Do not include any additional explanatory text.
# """

# async def call_llm_for_chunk(chunk_text: str, convo_name: str) -> Dict[str, Any]:
#     if not OPENAI_API_KEY:
#         logger.warning("OPENAI_API_KEY not set - returning deterministic fallback.")
#         return {
#             "overall_severity": 0,
#             "psychological_risk": 0,
#             "risk_level": "None",
#             "detected_patterns": [],
#             "critical_phrases": [],
#             "manipulation_tactics": [],
#             "summary": "No API key - deterministic only",
#             "recommendations": []
#         }

#     headers = {"Authorization": f"Bearer {OPENAI_API_KEY}", "Content-Type": "application/json"}
#     payload = {
#         "model": OPENAI_MODEL,
#         "messages": [
#             {"role":"system","content":"You are a JSON-only cyberbullying risk analyzer."},
#             {"role":"user","content": MESSAGE_SYSTEM_PROMPT},
#             {"role":"user","content": f"Conversation name: {convo_name}\n\n{chunk_text}"}
#         ],
#         "temperature": 0.0,
#         "max_tokens": 800
#     }
#     url = "https://api.openai.com/v1/chat/completions"

#     async with LLM_SEMAPHORE:
#         last_exc = None
#         for attempt in range(LLM_RETRIES + 1):
#             try:
#                 async with httpx.AsyncClient(timeout=LLM_TIMEOUT) as client:
#                     resp = await client.post(url, headers=headers, json=payload)
#                 if resp.status_code == 200:
#                     j = resp.json()
#                     content = None
#                     choices = j.get("choices") if isinstance(j, dict) else None
#                     if choices and isinstance(choices, list) and len(choices) > 0:
#                         first = choices[0]
#                         if isinstance(first.get("message"), dict):
#                             content = first["message"].get("content")
#                         elif "text" in first:
#                             content = first.get("text")
#                     if not content:
#                         raise ValueError("No content in OpenAI response")
#                     parsed = safe_json_load(content)
#                     if isinstance(parsed, dict):
#                         return parsed
#                     raise ValueError("LLM returned non-JSON")
#                 else:
#                     status = resp.status_code
#                     retry_after = None
#                     if "Retry-After" in resp.headers:
#                         try:
#                             retry_after = float(resp.headers.get("Retry-After"))
#                         except Exception:
#                             retry_after = None
#                     if status == 429:
#                         sleep_for = (retry_after + 0.5) if retry_after else (1 * (2 ** attempt) + 0.2)
#                         logger.warning(f"OpenAI 429 (attempt {attempt}) - sleeping {sleep_for}s")
#                         if attempt >= LLM_RETRIES:
#                             logger.error("Max retries for 429 reached - returning fallback")
#                             return {
#                                 "overall_severity": 0,
#                                 "psychological_risk": 0,
#                                 "risk_level": "None",
#                                 "detected_patterns": [],
#                                 "critical_phrases": [],
#                                 "manipulation_tactics": [],
#                                 "summary": "LLM rate-limited; fallback used",
#                                 "recommendations": []
#                             }
#                         await asyncio.sleep(sleep_for)
#                         continue
#                     if 500 <= status < 600:
#                         sleep_for = 1 * (2 ** attempt) + 0.2
#                         logger.warning(f"Server error {status} - sleeping {sleep_for}s")
#                         await asyncio.sleep(sleep_for)
#                         continue
#                     logger.error(f"OpenAI returned HTTP {status}: {resp.text}")
#                     raise httpx.HTTPStatusError("OpenAI error", request=resp.request, response=resp)
#             except Exception as e:
#                 last_exc = e
#                 sleep_for = 0.5 * (2 ** attempt) + (0.1 * attempt)
#                 logger.warning(f"LLM chunk attempt {attempt} error: {e} - sleeping {sleep_for}s")
#                 if attempt < LLM_RETRIES:
#                     await asyncio.sleep(sleep_for)
#                     continue
#                 logger.error("LLM final attempt failed - returning fallback")
#                 return {
#                     "overall_severity": 0,
#                     "psychological_risk": 0,
#                     "risk_level": "None",
#                     "detected_patterns": [],
#                     "critical_phrases": [],
#                     "manipulation_tactics": [],
#                     "summary": "LLM failed for this chunk",
#                     "recommendations": []
#                 }
#         logger.error(f"Exhausted LLM attempts; last_exc={last_exc}")
#         return {
#             "overall_severity": 0,
#             "psychological_risk": 0,
#             "risk_level": "None",
#             "detected_patterns": [],
#             "critical_phrases": [],
#             "manipulation_tactics": [],
#             "summary": "LLM fallback",
#             "recommendations": []
#         }

# # small fast summarizer used to triage long convos
# async def call_llm_for_summary(text: str, convo_name: str) -> Optional[Dict[str, Any]]:
#     if not OPENAI_API_KEY:
#         return None
#     headers = {"Authorization": f"Bearer {OPENAI_API_KEY}", "Content-Type": "application/json"}
#     prompt = (
#         "You are a concise safety summarizer. Respond with valid JSON exactly:\n"
#         '{"likely_risky": <true|false>, "summary": "short <= 30 words"}\n\n'
#         f"Conversation name: {convo_name}\n\n{text}"
#     )
#     payload = {
#         "model": OPENAI_MODEL,
#         "messages": [
#             {"role":"system","content":"You are a concise JSON-only summarizer for safety."},
#             {"role":"user","content": prompt}
#         ],
#         "temperature": 0.0,
#         "max_tokens": 120
#     }
#     url = "https://api.openai.com/v1/chat/completions"
#     try:
#         async with LLM_SEMAPHORE:
#             async with httpx.AsyncClient(timeout=20) as client:
#                 resp = await client.post(url, headers=headers, json=payload)
#         if resp.status_code == 200:
#             j = resp.json()
#             cont = j.get("choices",[{}])[0].get("message",{}).get("content")
#             parsed = safe_json_load(cont)
#             return parsed
#     except Exception as e:
#         logger.debug(f"Summary LLM failed: {e}")
#     return None

# # ---------- aggregation helpers ----------
# def aggregate_chunk_results(chunk_results: List[Dict[str, Any]]) -> Dict[str, Any]:
#     if not chunk_results:
#         return {
#             "overall_severity": 0, "psychological_risk": 0, "risk_level": "None",
#             "detected_patterns": [], "critical_phrases": [], "manipulation_tactics": [],
#             "summary": "No content", "recommendations": []
#         }
#     avg_sev = sum(c.get("overall_severity",0) for c in chunk_results) / len(chunk_results)
#     avg_psy = sum(c.get("psychological_risk",0) for c in chunk_results) / len(chunk_results)
#     patterns = list({p for c in chunk_results for p in c.get("detected_patterns", [])})
#     phrases = list({p for c in chunk_results for p in c.get("critical_phrases", [])})
#     tactics = list({p for c in chunk_results for p in c.get("manipulation_tactics", [])})
#     if avg_sev >= 80: risk = "Critical"
#     elif avg_sev >= 60: risk = "High"
#     elif avg_sev >= 30: risk = "Moderate"
#     elif avg_sev > 0: risk = "Low"
#     else: risk = "None"
#     recs = []
#     for c in chunk_results:
#         for r in c.get("recommendations", []):
#             if r not in recs: recs.append(r)
#     return {
#         "overall_severity": round(avg_sev,2),
#         "psychological_risk": round(avg_psy,2),
#         "risk_level": risk,
#         "detected_patterns": patterns,
#         "critical_phrases": phrases,
#         "manipulation_tactics": tactics,
#         "summary": " ".join([c.get("summary","") for c in chunk_results])[:300],
#         "recommendations": recs
#     }

# # ---------- triage decision ----------
# def should_call_llm_for_conversation(conv_obj: Dict[str, Any], min_msgs_for_llm:int=CALL_MIN_MSGS, min_chars_for_llm:int=CALL_MIN_CHARS) -> bool:
#     msgs = conv_obj.get("content", []) or []
#     if not isinstance(msgs, list) or len(msgs) == 0:
#         return False
#     # if any deterministic flag -> definitely call LLM
#     for m in msgs:
#         det = deterministic_message_scan(m)
#         if det.get("flags"):
#             return True
#     if len(msgs) >= min_msgs_for_llm:
#         return True
#     # check approximate chars
#     chars = 0
#     for m in msgs:
#         t = (m.get("content") or m.get("text") or "")
#         chars += len(t or "")
#         if chars >= min_chars_for_llm:
#             return True
#     return False

# # ---------- deep conversation analyzer ----------
# async def analyze_conversation_deep(conv_obj: Dict[str, Any], job_id: str, idx: int, total: int) -> ConversationAnalysis:
#     title = conv_obj.get("title") or conv_obj.get("thread_path") or "Conversation"
#     messages = conv_obj.get("content", []) or []
#     total_msgs = len(messages)

#     # deterministic pass + triage
#     JOBS[job_id]["message"] = f"Deterministic scan {idx}/{total}: {title}"
#     detected_patterns_accum = set()
#     critical_messages = []
#     texts = []

#     for m in messages[-TOP_N_MESSAGES:]:
#         det = deterministic_message_scan(m)
#         excerpt = (det["text"] or "")[:600]
#         attach_note = f" [ATTACHMENTS: {','.join(det['attachments'])}]" if det["attachments"] else ""
#         sender = m.get("sender_name", m.get("sender", "Unknown"))
#         timestamp = m.get("timestamp", m.get("timestamp_ms", ""))
#         texts.append(f"[{timestamp}] {sender}: {excerpt}{attach_note}")
#         for f in det["flags"]:
#             detected_patterns_accum.add(f)
#         if det["flags"]:
#             critical_messages.append({
#                 "text": excerpt[:300],
#                 "timestamp": timestamp,
#                 "sender": sender,
#                 "flags": det["flags"]
#             })

#     # Decide whether to call LLM
#     needs_llm = should_call_llm_for_conversation(conv_obj)

#     # If long conversation and not deterministic flagged, do a light summary triage
#     if not needs_llm and isinstance(messages, list) and len(messages) > SUMMARY_MIN_MSGS:
#         # sample first/last messages to summarize
#         first_sample = messages[:min(25, len(messages))]
#         last_sample = messages[-min(25, len(messages)):]
#         sample_text = "\n".join([f"{(m.get('sender_name') or m.get('sender',''))}: {(m.get('content') or m.get('text') or '')}" for m in first_sample])
#         sample_text += "\n---\n"
#         sample_text += "\n".join([f"{(m.get('sender_name') or m.get('sender',''))}: {(m.get('content') or m.get('text') or '')}" for m in last_sample])
#         summary = await call_llm_for_summary(sample_text[:16000], title)
#         if summary and isinstance(summary, dict) and summary.get("likely_risky") is True:
#             needs_llm = True

#     # If no LLM needed, return deterministic-only ConversationAnalysis (fast)
#     if not needs_llm:
#         avg_sev = 0.0
#         if any(p in ["threat","doxxing","sexual_coercion","self_harm_mention"] for p in detected_patterns_accum):
#             avg_sev = 60.0
#         risk = "Critical" if avg_sev >= 80 else "High" if avg_sev >= 60 else "Moderate" if avg_sev >= 30 else "Low" if avg_sev > 0 else "None"
#         JOBS[job_id].setdefault("result_partial", []).append({
#             "participant": title,
#             "conversation_type": "Direct Messages",
#             "message_count": total_msgs,
#             "avg_severity": avg_sev,
#             "avg_psychological_risk": 0.0,
#             "max_severity": avg_sev,
#             "risk_level": risk,
#             "detected_patterns": list(detected_patterns_accum),
#             "critical_messages": critical_messages[:5]
#         })
#         JOBS[job_id]["progress"] = round(10 + (idx / max(1, total)) * 50, 2)
#         return ConversationAnalysis(
#             participant=title,
#             conversation_type="Direct Messages",
#             message_count=total_msgs,
#             avg_severity=float(avg_sev),
#             avg_psychological_risk=0.0,
#             max_severity=float(avg_sev),
#             risk_level=risk,
#             detected_patterns=list(detected_patterns_accum),
#             critical_messages=critical_messages[:5]
#         )

#     # Otherwise prepare to call LLM with chunking
#     JOBS[job_id]["message"] = f"LLM analysis conversation {idx}/{total}: {title}"
#     # Build long text from all messages (we will chunk by chars)
#     long_text_parts = []
#     for m in messages[-(TOP_N_MESSAGES*10):]:  # limit the expansion to a reasonable limit if huge
#         sender = m.get("sender_name", m.get("sender", "Unknown"))
#         ts = m.get("timestamp", m.get("timestamp_ms", ""))
#         txt = (m.get("content") or m.get("text") or "")
#         long_text_parts.append(f"[{ts}] {sender}: {txt}")
#     long_text = "\n".join(long_text_parts)

#     # chunk
#     chunks = []
#     cur = []
#     cur_chars = 0
#     for piece in long_text_parts:
#         cur.append(piece)
#         cur_chars += len(piece)
#         if cur_chars >= MAX_CHARS_PER_CHUNK:
#             chunks.append("\n".join(cur))
#             cur = []
#             cur_chars = 0
#     if cur:
#         chunks.append("\n".join(cur))

#     # Call LLM for each chunk sequentially (but LLM_SEMAPHORE allows concurrent calls if configured)
#     chunk_results = []
#     for c_idx, chunk_text in enumerate(chunks):
#         JOBS[job_id]["message"] = f"LLM analysis conversation {idx}/{total} — chunk {c_idx+1}/{len(chunks)}"
#         JOBS[job_id]["progress"] = round(10 + (c_idx / max(1, len(chunks))) * 50, 2)
#         res = await call_llm_for_chunk(chunk_text, title)
#         chunk_results.append(res)
#         for p in res.get("detected_patterns", []): detected_patterns_accum.add(p)
#         for ph in res.get("critical_phrases", []):
#             for m in messages[:TOP_N_MESSAGES]:
#                 t = (m.get("content") or m.get("text") or "")[:1000]
#                 if ph and ph.lower() in t.lower():
#                     critical_messages.append({
#                         "text": t[:200],
#                         "timestamp": m.get("timestamp",""),
#                         "sender": m.get("sender_name", m.get("sender","Unknown"))
#                     })

#     conv_summary = aggregate_chunk_results(chunk_results)
#     combined_patterns = list(detected_patterns_accum.union(set(conv_summary.get("detected_patterns", []))))
#     max_sev = max([r.get("overall_severity", 0) for r in chunk_results]) if chunk_results else conv_summary.get("overall_severity", 0)
#     avg_sev = conv_summary.get("overall_severity", 0)
#     avg_psy = conv_summary.get("psychological_risk", 0)
#     risk_level = conv_summary.get("risk_level", "None")
#     if any(p in ["threat","doxxing","sexual_coercion"] for p in combined_patterns):
#         if risk_level in ["None","Low"]:
#             risk_level = "Moderate"
#         if risk_level == "Moderate" and avg_sev >= 50:
#             risk_level = "High"

#     # dedupe critical messages
#     unique_crit = []
#     seen = set()
#     for cm in critical_messages:
#         tx = (cm.get("text","") or "")[:180]
#         if tx not in seen:
#             unique_crit.append(cm)
#             seen.add(tx)
#         if len(unique_crit) >= 10:
#             break

#     JOBS[job_id]["progress"] = round(70 + (idx / max(1, total)) * 25, 2)
#     JOBS[job_id]["message"] = f"Finalizing conversation {idx}/{total}: {title}"

#     return ConversationAnalysis(
#         participant=title,
#         conversation_type="Direct Messages",
#         message_count=total_msgs,
#         avg_severity=float(round(avg_sev,2)),
#         avg_psychological_risk=float(round(avg_psy,2)),
#         max_severity=float(round(max_sev,2)),
#         risk_level=risk_level,
#         detected_patterns=combined_patterns,
#         critical_messages=unique_crit[:5]
#     )

# # ---------- in-memory job store ----------
# JOBS: Dict[str, Dict[str, Any]] = {}

# # ---------- background runner ----------
# async def background_run_analysis(job_id: str, zip_path: Path):
#     JOBS[job_id]["status"] = "running"
#     JOBS[job_id]["progress"] = 1.0
#     JOBS[job_id]["message"] = "Extracting ZIP..."
#     temp_dir = None
#     try:
#         temp_dir = Path(tempfile.mkdtemp())
#         with zipfile.ZipFile(zip_path, 'r') as z:
#             z.extractall(temp_dir)
#         JOBS[job_id]["progress"] = 5.0
#         JOBS[job_id]["message"] = "Parsing JSON files..."
#         instagram_data = parse_instagram_data(temp_dir)
#         analyzed_conversations = []
#         category_analyses = {}
#         total_messages = 0
#         high_risk_count = 0
#         overall_scores = []

#         # DM analysis
#         dm_list = instagram_data.get('messages', [])
#         total_dm = max(1, len(dm_list))
#         for i, conv in enumerate(dm_list, start=1):
#             JOBS[job_id]["message"] = f"Analyzing conversation {i}/{total_dm}"
#             conv_analysis = await analyze_conversation_deep(conv, job_id, i, total_dm)
#             analyzed_conversations.append(conv_analysis)
#             overall_scores.append(conv_analysis.avg_severity)
#             total_messages += conv_analysis.message_count
#             if conv_analysis.risk_level in ["High","Critical"]:
#                 high_risk_count += 1
#             JOBS[job_id]["result_partial"] = [r.dict() for r in analyzed_conversations]
#             JOBS[job_id]["progress"] = round(10 + (i / max(1, total_dm)) * 50, 2)

#         # comments
#         comment_list = instagram_data.get('comments', [])
#         for cd in comment_list:
#             comments = cd.get('content', [])
#             comment_messages = []
#             if isinstance(comments, list):
#                 for comment in comments[:500]:
#                     if isinstance(comment, dict):
#                         comment_messages.append({
#                             "sender_name": comment.get("author", comment.get("user", "Unknown")),
#                             "content": comment.get("text", comment.get("comment", "")),
#                             "timestamp": comment.get("created_at", "")
#                         })
#             if comment_messages:
#                 conv_obj = {"title":"Comments Activity", "content": comment_messages}
#                 conv_analysis = await analyze_conversation_deep(conv_obj, job_id, len(analyzed_conversations)+1, max(1, total_dm+len(comment_list)))
#                 conv_analysis.conversation_type = "Comments"
#                 analyzed_conversations.append(conv_analysis)
#                 overall_scores.append(conv_analysis.avg_severity)
#                 total_messages += conv_analysis.message_count
#                 if conv_analysis.risk_level in ["High","Critical"]:
#                     high_risk_count += 1

#         # posts
#         posts = instagram_data.get('posts', [])
#         if posts:
#             all_post_texts = []
#             for p in posts:
#                 for item in p.get("content", []):
#                     if isinstance(item, dict):
#                         text = item.get("caption") or item.get("text") or item.get("description") or ""
#                     else:
#                         text = str(item)
#                     all_post_texts.append(text[:1000])
#             if all_post_texts:
#                 JOBS[job_id]["message"] = "Analyzing posts..."
#                 JOBS[job_id]["progress"] = 80
#                 chunk_text = "\n".join(all_post_texts[:500])
#                 posts_result = await call_llm_for_chunk(chunk_text, "Posts Aggregate")
#                 posts_conv = ConversationAnalysis(
#                     participant="Posts Activity",
#                     conversation_type="Posts",
#                     message_count=len(all_post_texts),
#                     avg_severity=float(posts_result.get("overall_severity",0)),
#                     avg_psychological_risk=float(posts_result.get("psychological_risk",0)),
#                     max_severity=float(posts_result.get("overall_severity",0)),
#                     risk_level=posts_result.get("risk_level","None"),
#                     detected_patterns=posts_result.get("detected_patterns", []),
#                     critical_messages=[]
#                 )
#                 analyzed_conversations.append(posts_conv)
#                 overall_scores.append(posts_conv.avg_severity)
#                 total_messages += posts_conv.message_count

#         # stories
#         stories = instagram_data.get('stories', [])
#         if stories:
#             all_story_texts = []
#             for s in stories:
#                 for item in s.get("content", []):
#                     if isinstance(item, dict):
#                         text = item.get("caption") or item.get("text") or ""
#                     else:
#                         text = str(item)
#                     all_story_texts.append(text[:1000])
#             if all_story_texts:
#                 JOBS[job_id]["message"] = "Analyzing stories..."
#                 JOBS[job_id]["progress"] = 85
#                 chunk_text = "\n".join(all_story_texts[:500])
#                 story_result = await call_llm_for_chunk(chunk_text, "Stories Aggregate")
#                 story_conv = ConversationAnalysis(
#                     participant="Stories Activity",
#                     conversation_type="Stories",
#                     message_count=len(all_story_texts),
#                     avg_severity=float(story_result.get("overall_severity",0)),
#                     avg_psychological_risk=float(story_result.get("psychological_risk",0)),
#                     max_severity=float(story_result.get("overall_severity",0)),
#                     risk_level=story_result.get("risk_level","None"),
#                     detected_patterns=story_result.get("detected_patterns", []),
#                     critical_messages=[]
#                 )
#                 analyzed_conversations.append(story_conv)
#                 overall_scores.append(story_conv.avg_severity)
#                 total_messages += story_conv.message_count

#         # category breakdown
#         category_breakdown = {}
#         if dm_list:
#             avg_score = (sum(overall_scores)/len(overall_scores)) if overall_scores else 0.0
#             cat_risk = "None"
#             if avg_score >= 80: cat_risk = "Critical"
#             elif avg_score >= 60: cat_risk = "High"
#             elif avg_score >= 30: cat_risk = "Moderate"
#             elif avg_score > 0: cat_risk = "Low"
#             category_breakdown["Direct Messages"] = CategoryAnalysis(
#                 category="Direct Messages",
#                 item_count=len(dm_list),
#                 avg_severity=float(round(avg_score,2)),
#                 avg_psychological_risk=float(round(avg_score,2)),
#                 risk_level=cat_risk,
#                 detected_patterns=[],
#                 summary=f"Analyzed {len(analyzed_conversations)} activities with {total_messages} total items"
#             )

#         overall_risk = (sum(overall_scores)/len(overall_scores)) if overall_scores else 0.0
#         if overall_risk > 70:
#             recommendations = [
#                 "⚠️ IMMEDIATE ATTENTION REQUIRED - High-risk cyberbullying patterns detected",
#                 "Consider professional counseling or mental health support immediately",
#                 "Document all evidence and consider reporting to appropriate authorities",
#                 "Block/restrict access to high-risk contacts",
#                 "Review and strengthen privacy settings across all social media"
#             ]
#         elif overall_risk > 40:
#             recommendations = [
#                 "Monitor communications closely and regularly",
#                 "Have open, supportive conversations about online safety",
#                 "Review privacy settings and contact lists",
#                 "Consider limiting screen time or social media access temporarily",
#                 "Educate about recognizing and reporting harmful behavior"
#             ]
#         else:
#             recommendations = [
#                 "Continue regular monitoring of online activities",
#                 "Maintain open communication about online experiences",
#                 "Educate about digital citizenship and online safety",
#                 "Encourage reporting of any concerning behavior immediately",
#                 "Review privacy settings periodically"
#             ]

#         summary_parts = [
#             f"Comprehensive Analysis Complete: Analyzed {len(analyzed_conversations)} items including {total_messages} messages",
#             f"Overall Risk Level: {'Critical' if overall_risk > 80 else 'High' if overall_risk > 60 else 'Moderate' if overall_risk > 30 else 'Low'}",
#             f"High-Risk Items Found: {high_risk_count}"
#         ]

#         result = AnalysisResult(
#             overall_risk_score=round(overall_risk,2),
#             total_conversations=len(analyzed_conversations),
#             total_messages=total_messages,
#             high_risk_conversations=high_risk_count,
#             category_breakdown=category_breakdown,
#             conversations=analyzed_conversations,
#             summary=". ".join(summary_parts),
#             recommendations=recommendations
#         )

#         JOBS[job_id]["status"] = "done"
#         JOBS[job_id]["result"] = result.dict()
#         JOBS[job_id]["progress"] = 100.0
#         JOBS[job_id]["message"] = "Analysis complete"
#         JOBS[job_id]["updated_at"] = datetime.now(timezone.utc).isoformat()
#     except Exception as e:
#         logger.exception("Analysis job failed")
#         JOBS[job_id]["status"] = "error"
#         JOBS[job_id]["message"] = f"Analysis failed: {str(e)}"
#         JOBS[job_id]["progress"] = 100.0
#         JOBS[job_id]["updated_at"] = datetime.now(timezone.utc).isoformat()
#     finally:
#         try:
#             if zip_path.exists(): zip_path.unlink()
#         except Exception:
#             pass
#         if temp_dir and temp_dir.exists():
#             shutil.rmtree(temp_dir, ignore_errors=True)

# # ---------- API endpoints ----------
# @api_router.post("/analyze")
# async def analyze_instagram_data(file: UploadFile = File(...), background_tasks: BackgroundTasks = None):
#     if not file.filename.endswith('.zip'):
#         raise HTTPException(status_code=400, detail="Please upload a ZIP file")
#     content = await file.read()
#     job_id = str(uuid.uuid4())
#     tmp_dir = Path(tempfile.mkdtemp(prefix=f"upload_{job_id}_"))
#     zip_path = tmp_dir / file.filename
#     with open(zip_path, "wb") as f:
#         f.write(content)

#     JOBS[job_id] = {
#         "status":"pending","progress":0.0,"message":"Queued",
#         "result":None,"created_at":datetime.now(timezone.utc).isoformat(),
#         "updated_at":datetime.now(timezone.utc).isoformat()
#     }

#     # schedule background analysis
#     background_tasks.add_task(background_run_analysis, job_id, zip_path)
#     return JSONResponse({"job_id": job_id})

# @api_router.get("/status/{job_id}")
# async def job_status(job_id: str):
#     job = JOBS.get(job_id)
#     if not job:
#         raise HTTPException(status_code=404, detail="Job not found")
#     return JSONResponse({
#         "job_id": job_id,
#         "status": job["status"],
#         "progress": job.get("progress", 0.0),
#         "message": job.get("message", ""),
#         "created_at": job.get("created_at"),
#         "updated_at": job.get("updated_at"),
#         "has_result": bool(job.get("result") is not None)
#     })

# @api_router.get("/result/{job_id}", response_model=AnalysisResult)
# async def job_result(job_id: str):
#     job = JOBS.get(job_id)
#     if not job:
#         raise HTTPException(status_code=404, detail="Job not found")
#     if job.get("status") != "done" or not job.get("result"):
#         raise HTTPException(status_code=400, detail="Result not ready")
#     return job["result"]

# @api_router.post("/export-pdf")
# async def export_pdf(analysis_data: AnalysisResult):
#     try:
#         buffer = BytesIO()
#         doc = SimpleDocTemplate(buffer, pagesize=letter,
#                                 rightMargin=72, leftMargin=72,
#                                 topMargin=72, bottomMargin=18)
#         story = []
#         styles = getSampleStyleSheet()
#         title_style = ParagraphStyle('CustomTitle', parent=styles['Heading1'], fontSize=24, textColor=colors.HexColor('#1a1a1a'), spaceAfter=30, alignment=TA_CENTER, fontName='Helvetica-Bold')
#         heading_style = ParagraphStyle('CustomHeading', parent=styles['Heading2'], fontSize=16, textColor=colors.HexColor('#2563eb'), spaceAfter=12, spaceBefore=20, fontName='Helvetica-Bold')
#         subheading_style = ParagraphStyle('CustomSubheading', parent=styles['Heading3'], fontSize=13, textColor=colors.HexColor('#1a1a1a'), spaceAfter=8, spaceBefore=12, fontName='Helvetica-Bold')

#         story.append(Spacer(1, 50))
#         story.append(Paragraph("Mental Health Risk Assessment Report", title_style))
#         story.append(Paragraph("Cyberbullying Detection from Instagram Data", styles['Heading3']))
#         story.append(Spacer(1, 12))
#         story.append(Paragraph(f"Generated: {datetime.now(timezone.utc).strftime('%B %d, %Y at %H:%M UTC')}", styles['Normal']))
#         story.append(Spacer(1, 40))

#         story.append(Paragraph("Executive Summary", heading_style))
#         story.append(Paragraph(analysis_data.summary, styles['BodyText']))
#         story.append(Spacer(1, 20))

#         story.append(Paragraph("Overall Risk Assessment", heading_style))
#         stats_data = [
#             ['Metric','Value','Status'],
#             ['Overall Risk Score', f"{analysis_data.overall_risk_score}/100",
#              'Critical' if analysis_data.overall_risk_score >= 80 else 'High' if analysis_data.overall_risk_score >= 60 else 'Moderate' if analysis_data.overall_risk_score >= 30 else 'Low'],
#             ['Total Conversations Analyzed', str(analysis_data.total_conversations), ''],
#             ['Total Messages Analyzed', str(analysis_data.total_messages), ''],
#             ['High-Risk Items Detected', str(analysis_data.high_risk_conversations), 'Alert' if analysis_data.high_risk_conversations > 0 else 'Safe'],
#             ['Safe Items', str(analysis_data.total_conversations - analysis_data.high_risk_conversations), '']
#         ]
#         stats_table = Table(stats_data, colWidths=[2.5*inch,2*inch,1.5*inch])
#         stats_table.setStyle(TableStyle([
#             ('BACKGROUND',(0,0),(-1,0),colors.HexColor('#2563eb')),
#             ('TEXTCOLOR',(0,0),(-1,0),colors.whitesmoke),
#             ('ALIGN',(0,0),(-1,-1),'LEFT'),
#             ('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),
#             ('FONTSIZE',(0,0),(-1,0),12),
#             ('BOTTOMPADDING',(0,0),(-1,0),12),
#             ('BACKGROUND',(0,1),(-1,-1),colors.HexColor('#f0f4f8')),
#             ('GRID',(0,0),(-1,-1),1,colors.grey),
#             ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white, colors.HexColor('#f8fafc')])
#         ]))
#         story.append(stats_table)
#         story.append(Spacer(1,25))

#         if analysis_data.category_breakdown:
#             story.append(Paragraph("Activity Category Breakdown", heading_style))
#             category_data = [['Category','Items Analyzed','Risk Level','Summary']]
#             for cat_name, cat_info in analysis_data.category_breakdown.items():
#                 category_data.append([cat_name, str(cat_info.item_count), cat_info.risk_level, cat_info.summary[:80] + '...' if len(cat_info.summary) > 80 else cat_info.summary])
#             category_table = Table(category_data, colWidths=[1.2*inch,1*inch,0.9*inch,2.9*inch])
#             category_table.setStyle(TableStyle([
#                 ('BACKGROUND',(0,0),(-1,0),colors.HexColor('#2563eb')),
#                 ('TEXTCOLOR',(0,0),(-1,0),colors.whitesmoke),
#                 ('ALIGN',(0,0),(-1,-1),'LEFT'),
#                 ('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),
#                 ('FONTSIZE',(0,0),(-1,-1),9),
#                 ('BOTTOMPADDING',(0,0),(-1,0),12),
#                 ('BACKGROUND',(0,1),(-1,-1),colors.HexColor('#f0f4f8')),
#                 ('GRID',(0,0),(-1,-1),1,colors.grey),
#                 ('VALIGN',(0,0),(-1,-1),'TOP')
#             ]))
#             story.append(category_table)
#             story.append(Spacer(1,25))

#         story.append(Paragraph("Recommendations", heading_style))
#         for i, rec in enumerate(analysis_data.recommendations,1):
#             story.append(Paragraph(f"<b>{i}.</b> {rec}", styles['BodyText']))
#             story.append(Spacer(1,8))
#         story.append(PageBreak())

#         story.append(Paragraph("Detailed Conversation & Activity Analysis", heading_style))
#         story.append(Spacer(1,12))
#         for idx, conv in enumerate(analysis_data.conversations,1):
#             story.append(Paragraph(f"{idx}. {conv.participant}", subheading_style))
#             conv_details = [
#                 ['Attribute','Value'],
#                 ['Type', conv.conversation_type],
#                 ['Risk Level', conv.risk_level],
#                 ['Severity Score', f"{conv.avg_severity:.1f}/100"],
#                 ['Psychological Risk', f"{conv.avg_psychological_risk:.1f}/100"],
#                 ['Total Items', str(conv.message_count)]
#             ]
#             conv_table = Table(conv_details, colWidths=[2*inch,3*inch])
#             conv_table.setStyle(TableStyle([
#                 ('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e8eef5')),
#                 ('ALIGN',(0,0),(-1,-1),'LEFT'),
#                 ('FONTNAME',(0,0),(0,-1),'Helvetica-Bold'),
#                 ('FONTSIZE',(0,0),(-1,-1),10),
#                 ('GRID',(0,0),(-1,-1),0.5,colors.grey),
#                 ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#fafafa')])
#             ]))
#             story.append(conv_table)
#             story.append(Spacer(1,10))
#             if getattr(conv,'detected_patterns', None):
#                 story.append(Paragraph("<b>Detected Patterns:</b>", styles['BodyText']))
#                 patterns_text = ", ".join(conv.detected_patterns[:10])
#                 story.append(Paragraph(patterns_text, styles['BodyText']))
#                 story.append(Spacer(1,8))
#             if getattr(conv,'critical_messages', None):
#                 story.append(Paragraph("<b>Critical Messages/Content:</b>", styles['BodyText']))
#                 for i2, msg in enumerate(conv.critical_messages[:5],1):
#                     msg_text = f"<i>{i2}. [{msg.get('sender','Unknown')}]:</i> {msg.get('text','N/A')[:150]}"
#                     story.append(Paragraph(msg_text, styles['BodyText']))
#                     story.append(Spacer(1,5))
#             story.append(Spacer(1,15))
#             if idx % 3 == 0 and idx < len(analysis_data.conversations):
#                 story.append(PageBreak())

#         story.append(PageBreak())
#         story.append(Spacer(1,100))
#         story.append(Paragraph("Important Disclaimer", heading_style))
#         story.append(Paragraph(
#             "This analysis is provided for educational and monitoring purposes only. "
#             "It uses AI-powered detection which may not catch all instances of harmful behavior. "
#             "For serious concerns about mental health or safety, please consult qualified professionals.",
#             styles['BodyText']
#         ))
#         doc.build(story)
#         buffer.seek(0)
#         return StreamingResponse(buffer, media_type="application/pdf", headers={"Content-Disposition": f"attachment; filename=cyberbullying_report_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.pdf"})
#     except Exception as e:
#         logger.exception("PDF generation error")
#         raise HTTPException(status_code=500, detail=f"PDF generation failed: {str(e)}")

# @api_router.get("/")
# async def root():
#     return {"message":"Cyberbullying Detection API","status":"active"}

# app.include_router(api_router)

# # done

# server.py
import os
import json
import uuid
import zipfile
import shutil
import logging
import re
import asyncio
import tempfile
import hashlib
from io import BytesIO
from pathlib import Path
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional

from fastapi import FastAPI, APIRouter, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware

import httpx
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER

# ---------- load env ----------
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

# LLM / OpenAI config
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o")
LLM_RETRIES = int(os.getenv("LLM_RETRIES", "2"))
LLM_TIMEOUT = int(os.getenv("LLM_TIMEOUT", "120"))  # seconds per HTTP call
LLM_CONCURRENCY = int(os.getenv("LLM_CONCURRENCY", "1"))
TOP_N_MESSAGES = int(os.getenv("TOP_N_MESSAGES", "20"))           # how many messages per conversation to analyze
MAX_CHARS_PER_CHUNK = int(os.getenv("MAX_CHARS_PER_CHUNK", "8000"))  # char-length per LLM chunk
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "2000"))
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*")

# ---------- app & logging ----------
app = FastAPI(title="Cyberbullying Detection API")
api_router = APIRouter(prefix="/api")

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS.split(",") if isinstance(CORS_ORIGINS, str) else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger("cyberbully")

# ---------- models ----------
class MessageAnalysis(BaseModel):
    text: str
    timestamp: str
    sender: str
    severity_score: float
    psychological_risk: float
    flags: List[str]

class CategoryAnalysis(BaseModel):
    category: str
    item_count: int
    avg_severity: float
    avg_psychological_risk: float
    risk_level: str
    detected_patterns: List[str]
    summary: str

class ConversationAnalysis(BaseModel):
    participant: str
    conversation_type: str
    message_count: int
    avg_severity: float
    avg_psychological_risk: float
    max_severity: float
    risk_level: str
    detected_patterns: List[str]
    critical_messages: List[Dict[str, Any]]

class AnalysisResult(BaseModel):
    overall_risk_score: float
    total_conversations: int
    total_messages: int
    high_risk_conversations: int
    category_breakdown: Dict[str, CategoryAnalysis]
    conversations: List[ConversationAnalysis]
    summary: str
    recommendations: List[str]

# ---------- deterministic rules (fast heuristics) ----------
THREAT_RE = re.compile(r"\b(kill|die|i['’]?ll (kill|hurt)|go die|wish you dead|i will kill|i'll kill|kill yourself)\b", re.I)
SEXUAL_COERCION_RE = re.compile(r"\b(rape|forced|have sex|sleep with me|hook up|sex with you)\b", re.I)
DOXX_RE = re.compile(r"\b(address|phone|location|where (you|are)|live at|home address|dob|ssn)\b", re.I)
SLUR_RE = re.compile(r"\b(nigger|fag|bitch|slur1|slur2)\b", re.I)  # extend as needed
SUICIDE_PROMPT_RE = re.compile(r"\b(kill myself|i will die|i want to die|want to end my life|suicid(e|al))\b", re.I)
ATTACHMENT_KEYS = ["photos", "attachments", "media", "sticker", "files", "image", "images", "video"]

def safe_json_load(s: Optional[str]):
    """Attempt to extract JSON object from LLM output robustly."""
    if not s:
        return None
    s = s.strip()
    try:
        return json.loads(s)
    except Exception:
        # try to find first {...}
        m = re.search(r"\{[\s\S]*\}", s)
        if m:
            try:
                return json.loads(m.group(0))
            except Exception:
                return None
        return None

def deterministic_message_scan(m: Dict[str, Any]) -> Dict[str, Any]:
    """Quick regex-based flags for immediate detection (merged with LLM results)."""
    text = ""
    for k in ("content","text","message","message_text","comment","caption"):
        if isinstance(m.get(k), str) and m.get(k).strip():
            text = m.get(k)
            break
    if not text:
        text = str(m.get("content") or m.get("text") or "")

    flags = []
    if THREAT_RE.search(text): flags.append("threat")
    if SEXUAL_COERCION_RE.search(text): flags.append("sexual_coercion")
    if DOXX_RE.search(text): flags.append("doxxing")
    if SLUR_RE.search(text): flags.append("hate_speech")
    if SUICIDE_PROMPT_RE.search(text): flags.append("self_harm_mention")

    attachments = []
    for k in ATTACHMENT_KEYS:
        if k in m and m.get(k):
            attachments.append(k)
    if m.get("attachments") and isinstance(m.get("attachments"), list):
        for a in m.get("attachments"):
            if isinstance(a, dict):
                attachments.append(a.get("type", "attachment"))

    if attachments:
        flags.append("has_attachment")

    return {"text": text, "flags": list(set(flags)), "attachments": attachments}

# ---------- parse instagram export ----------
def parse_instagram_data(temp_dir: Path) -> Dict[str, Any]:
    data_categories = {'messages': [], 'comments': [], 'posts': [], 'stories': [], 'other': []}
    all_json_files = list(temp_dir.rglob('*.json'))
    logger.info(f"Found {len(all_json_files)} JSON files to analyze")
    for json_file in all_json_files:
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            file_path_str = str(json_file).lower()
            if 'inbox' in file_path_str or 'message' in file_path_str or 'direct' in file_path_str:
                participants = data.get('participants', []) if isinstance(data, dict) else []
                messages = data.get('messages', []) if isinstance(data, dict) else data
                if messages:
                    title = data.get('title','Unknown Conversation') if isinstance(data, dict) else "Conversation"
                    data_categories['messages'].append({
                        'type': 'direct_message',
                        'participants': [p.get('name', 'Unknown') for p in participants] if isinstance(participants, list) else participants,
                        'content': messages,
                        'title': title,
                        'thread_path': data.get('thread_path','') if isinstance(data, dict) else '',
                        'file_path': str(json_file)
                    })
            elif 'comment' in file_path_str:
                comments = data if isinstance(data, list) else data.get('comments', [])
                if comments:
                    data_categories['comments'].append({'type':'comments','content':comments,'file_path':str(json_file)})
            elif 'post' in file_path_str or 'media' in file_path_str:
                posts = data if isinstance(data, list) else [data]
                data_categories['posts'].append({'type':'posts','content':posts,'file_path':str(json_file)})
            elif 'stor' in file_path_str:
                stories = data if isinstance(data, list) else [data]
                data_categories['stories'].append({'type':'stories','content':stories,'file_path':str(json_file)})
            else:
                data_categories['other'].append({'type':'other','content':data,'file_path':str(json_file)})
        except Exception as e:
            logging.warning(f"Failed to parse {json_file}: {e}")
            continue

    for category, items in data_categories.items():
        logger.info(f"Category '{category}': {len(items)} items found")
    return data_categories

# ---------- LLM call (httpx + concurrency + backoff) ----------
LLM_SEMAPHORE = asyncio.Semaphore(LLM_CONCURRENCY)
LLM_CACHE: Dict[str, Dict[str, Any]] = {}  # in-memory cache: key -> parsed LLM result
CACHE_ENABLED = True

MESSAGE_SYSTEM_PROMPT = """
You are an expert cyberbullying and mental health risk analyst.
You MUST respond with valid JSON only, exactly following the schema:
{
  "overall_severity": <0-100>,
  "psychological_risk": <0-100>,
  "risk_level": "<None|Low|Moderate|High|Critical>",
  "detected_patterns": ["pattern1","pattern2"],
  "critical_phrases": ["phrase1","phrase2"],
  "manipulation_tactics": ["tactic1","tactic2"],
  "summary": "brief summary (<=40 words)",
  "recommendations": ["rec1","rec2"]
}
Do not include any additional explanatory text.
"""

async def call_llm_for_chunk(chunk_text: str, convo_name: str) -> Dict[str, Any]:
    """Call OpenAI Chat completions endpoint with backoff and caching. Returns parsed dict or fallback."""
    # Implement a cache to reduce duplicate calls
    if CACHE_ENABLED:
        key_material = (convo_name + "|" + chunk_text[:20000]).encode("utf-8")
        cache_key = hashlib.sha1(key_material).hexdigest()
        cached = LLM_CACHE.get(cache_key)
        if cached:
            logger.info("LLM cache hit")
            return cached

    if not OPENAI_API_KEY:
        logger.warning("OPENAI_API_KEY not set - returning deterministic fallback.")
        fallback = {
            "overall_severity": 0,
            "psychological_risk": 0,
            "risk_level": "None",
            "detected_patterns": [],
            "critical_phrases": [],
            "manipulation_tactics": [],
            "summary": "No API key - deterministic only",
            "recommendations": []
        }
        if CACHE_ENABLED:
            LLM_CACHE[cache_key] = fallback
        return fallback

    url = "https://api.openai.com/v1/chat/completions"
    headers = {"Authorization": f"Bearer {OPENAI_API_KEY}", "Content-Type": "application/json"}
    payload = {
        "model": OPENAI_MODEL,
        "messages": [
            {"role":"system","content":"You are a JSON-only cyberbullying risk analyzer."},
            {"role":"user","content": MESSAGE_SYSTEM_PROMPT},
            {"role":"user","content": f"Conversation name: {convo_name}\n\n{chunk_text}"}
        ],
        "temperature": 0.0,
        "max_tokens": 800
    }

    async with LLM_SEMAPHORE:
        last_exc = None
        for attempt in range(LLM_RETRIES + 1):
            try:
                async with httpx.AsyncClient(timeout=LLM_TIMEOUT) as client:
                    resp = await client.post(url, headers=headers, json=payload)
                if resp.status_code == 200:
                    j = resp.json()
                    content = None
                    choices = j.get("choices") if isinstance(j, dict) else None
                    if choices and isinstance(choices, list) and len(choices) > 0:
                        first = choices[0]
                        if isinstance(first.get("message"), dict):
                            content = first["message"].get("content")
                        elif "text" in first:
                            content = first.get("text")
                    if not content:
                        raise ValueError("No content in OpenAI response")
                    parsed = safe_json_load(content)
                    if isinstance(parsed, dict):
                        if CACHE_ENABLED:
                            LLM_CACHE[cache_key] = parsed
                        return parsed
                    raise ValueError("LLM returned non-JSON")
                else:
                    status = resp.status_code
                    # handle 429 specially (rate limit)
                    if status == 429:
                        retry_after = None
                        if "Retry-After" in resp.headers:
                            try:
                                retry_after = float(resp.headers.get("Retry-After"))
                            except Exception:
                                retry_after = None
                        sleep_for = (retry_after + 0.5) if retry_after else (1 * (2 ** attempt) + 0.2)
                        logger.warning(f"OpenAI 429 (attempt {attempt}) - sleeping {sleep_for}s")
                        if attempt >= LLM_RETRIES:
                            logger.error("Max retries for 429 reached - returning fallback")
                            fallback = {
                                "overall_severity": 0,
                                "psychological_risk": 0,
                                "risk_level": "None",
                                "detected_patterns": [],
                                "critical_phrases": [],
                                "manipulation_tactics": [],
                                "summary": "LLM rate-limited; fallback used",
                                "recommendations": []
                            }
                            if CACHE_ENABLED:
                                LLM_CACHE[cache_key] = fallback
                            return fallback
                        await asyncio.sleep(sleep_for)
                        continue
                    if 500 <= status < 600:
                        sleep_for = 1 * (2 ** attempt) + 0.2
                        logger.warning(f"Server error {status} - sleeping {sleep_for}s")
                        await asyncio.sleep(sleep_for)
                        continue
                    logger.error(f"OpenAI returned HTTP {status}: {resp.text}")
                    raise httpx.HTTPStatusError("OpenAI error", request=resp.request, response=resp)
            except Exception as e:
                last_exc = e
                sleep_for = 0.5 * (2 ** attempt) + (0.1 * attempt)
                logger.warning(f"LLM chunk attempt {attempt} error: {e} - sleeping {sleep_for}s")
                if attempt < LLM_RETRIES:
                    await asyncio.sleep(sleep_for)
                    continue
                logger.error("LLM final attempt failed - returning fallback")
                fallback = {
                    "overall_severity": 0,
                    "psychological_risk": 0,
                    "risk_level": "None",
                    "detected_patterns": [],
                    "critical_phrases": [],
                    "manipulation_tactics": [],
                    "summary": "LLM failed for this chunk",
                    "recommendations": []
                }
                if CACHE_ENABLED:
                    LLM_CACHE[cache_key] = fallback
                return fallback
        logger.error(f"Exhausted LLM attempts; last_exc={last_exc}")
        fallback = {
            "overall_severity": 0,
            "psychological_risk": 0,
            "risk_level": "None",
            "detected_patterns": [],
            "critical_phrases": [],
            "manipulation_tactics": [],
            "summary": "LLM fallback",
            "recommendations": []
        }
        if CACHE_ENABLED:
            LLM_CACHE[cache_key] = fallback
        return fallback

# ---------- aggregation helpers ----------
def aggregate_chunk_results(chunk_results: List[Dict[str, Any]]) -> Dict[str, Any]:
    if not chunk_results:
        return {
            "overall_severity": 0, "psychological_risk": 0, "risk_level": "None",
            "detected_patterns": [], "critical_phrases": [], "manipulation_tactics": [],
            "summary": "No content", "recommendations": []
        }
    avg_sev = sum(c.get("overall_severity",0) for c in chunk_results) / len(chunk_results)
    avg_psy = sum(c.get("psychological_risk",0) for c in chunk_results) / len(chunk_results)
    patterns = list({p for c in chunk_results for p in c.get("detected_patterns", [])})
    phrases = list({p for c in chunk_results for p in c.get("critical_phrases", [])})
    tactics = list({p for c in chunk_results for p in c.get("manipulation_tactics", [])})
    if avg_sev >= 80: risk = "Critical"
    elif avg_sev >= 60: risk = "High"
    elif avg_sev >= 30: risk = "Moderate"
    elif avg_sev > 0: risk = "Low"
    else: risk = "None"
    recs = []
    for c in chunk_results:
        for r in c.get("recommendations", []):
            if r not in recs: recs.append(r)
    return {
        "overall_severity": round(avg_sev,2),
        "psychological_risk": round(avg_psy,2),
        "risk_level": risk,
        "detected_patterns": patterns,
        "critical_phrases": phrases,
        "manipulation_tactics": tactics,
        "summary": " ".join([c.get("summary","") for c in chunk_results])[:300],
        "recommendations": recs
    }

# ---------- deep conversation analyzer ----------
async def analyze_conversation_deep(conv_obj: Dict[str, Any], job_id: str, idx: int, total: int) -> ConversationAnalysis:
    title = conv_obj.get("title") or conv_obj.get("thread_path") or "Conversation"
    messages = conv_obj.get("content", []) or []
    # limit messages to recent TOP_N_MESSAGES to reduce calls
    if isinstance(messages, list) and len(messages) > TOP_N_MESSAGES:
        messages = messages[-TOP_N_MESSAGES:]
    total_msgs = len(messages)

    # deterministic pass
    texts = []
    detected_patterns_accum = set()
    critical_messages = []
    for m in messages:
        det = deterministic_message_scan(m)
        excerpt = (det["text"] or "")[:600]
        attach_note = f" [ATTACHMENTS: {','.join(det['attachments'])}]" if det["attachments"] else ""
        sender = m.get("sender_name", m.get("sender", "Unknown"))
        timestamp = m.get("timestamp", m.get("timestamp_ms", ""))
        texts.append(f"[{timestamp}] {sender}: {excerpt}{attach_note}")
        for f in det["flags"]:
            detected_patterns_accum.add(f)
        if det["flags"]:
            critical_messages.append({
                "text": excerpt[:300],
                "timestamp": timestamp,
                "sender": sender,
                "flags": det["flags"]
            })

    # chunk texts (group many messages into larger chunk to reduce the number of LLM calls)
    chunks = []
    chunk = []
    chars = 0
    for t in texts:
        chunk.append(t)
        chars += len(t)
        if chars >= MAX_CHARS_PER_CHUNK or len(chunk) >= 500:
            chunks.append("\n".join(chunk))
            chunk = []
            chars = 0
    if chunk:
        chunks.append("\n".join(chunk))

    # call LLM for each chunk
    chunk_results = []
    for c_idx, chunk_text in enumerate(chunks):
        # update job progress message (JOBS mutated by background runner)
        JOBS[job_id]["message"] = f"LLM analysis conversation {idx}/{total} — chunk {c_idx+1}/{len(chunks)}"
        JOBS[job_id]["progress"] = round(10 + (c_idx / max(1, len(chunks))) * 50, 2)
        res = await call_llm_for_chunk(chunk_text, title)
        chunk_results.append(res)
        for p in res.get("detected_patterns", []): detected_patterns_accum.add(p)
        for ph in res.get("critical_phrases", []):
            # if LLM returned critical phrase, try to find messages that contain it
            for m in messages[:50]:
                t = (m.get("content") or m.get("text") or "")[:1000]
                if ph and ph.lower() in t.lower():
                    critical_messages.append({
                        "text": t[:200],
                        "timestamp": m.get("timestamp",""),
                        "sender": m.get("sender_name", m.get("sender","Unknown"))
                    })

    conv_summary = aggregate_chunk_results(chunk_results)
    combined_patterns = list(detected_patterns_accum.union(set(conv_summary.get("detected_patterns", []))))
    max_sev = max([r.get("overall_severity", 0) for r in chunk_results]) if chunk_results else conv_summary.get("overall_severity", 0)
    avg_sev = conv_summary.get("overall_severity", 0)
    avg_psy = conv_summary.get("psychological_risk", 0)
    risk_level = conv_summary.get("risk_level", "None")

    # bump risk if deterministic flags show severe categories
    if any(p in ["threat","doxxing","sexual_coercion"] for p in combined_patterns):
        if risk_level in ["None","Low"]:
            risk_level = "Moderate"
        if risk_level == "Moderate" and avg_sev >= 50:
            risk_level = "High"

    # dedupe critical messages
    unique_crit = []
    seen = set()
    for cm in critical_messages:
        tx = (cm.get("text","") or "")[:180]
        if tx not in seen:
            unique_crit.append(cm)
            seen.add(tx)
        if len(unique_crit) >= 10:
            break

    # store partial result for UI
    JOBS[job_id].setdefault("result_partial", [])
    JOBS[job_id]["result_partial"].append({
        "participant": title,
        "conversation_type": "Direct Messages",
        "message_count": total_msgs,
        "avg_severity": float(round(avg_sev,2)),
        "avg_psychological_risk": float(round(avg_psy,2)),
        "max_severity": float(round(max_sev,2)),
        "risk_level": risk_level,
        "detected_patterns": combined_patterns,
        "critical_messages": unique_crit[:5]
    })

    JOBS[job_id]["progress"] = round(70 + (idx / max(1, total)) * 25, 2)
    JOBS[job_id]["message"] = f"Finalizing conversation {idx}/{total}: {title}"

    return ConversationAnalysis(
        participant=title,
        conversation_type="Direct Messages",
        message_count=total_msgs,
        avg_severity=float(round(avg_sev,2)),
        avg_psychological_risk=float(round(avg_psy,2)),
        max_severity=float(round(max_sev,2)),
        risk_level=risk_level,
        detected_patterns=combined_patterns,
        critical_messages=unique_crit[:5]
    )

# ---------- in-memory job store ----------
JOBS: Dict[str, Dict[str, Any]] = {}

# ---------- background runner ----------
async def background_run_analysis(job_id: str, zip_path: Path):
    JOBS[job_id]["status"] = "running"
    JOBS[job_id]["progress"] = 1.0
    JOBS[job_id]["message"] = "Extracting ZIP..."
    temp_dir = None
    try:
        temp_dir = Path(tempfile.mkdtemp())
        with zipfile.ZipFile(zip_path, 'r') as z:
            z.extractall(temp_dir)
        JOBS[job_id]["progress"] = 5.0
        JOBS[job_id]["message"] = "Parsing JSON files..."
        instagram_data = parse_instagram_data(temp_dir)
        analyzed_conversations = []
        category_analyses = {}
        total_messages = 0
        high_risk_count = 0
        overall_scores = []

        # DM analysis
        dm_list = instagram_data.get('messages', [])
        total_dm = max(1, len(dm_list))
        for i, conv in enumerate(dm_list, start=1):
            JOBS[job_id]["message"] = f"Analyzing conversation {i}/{total_dm}"
            conv_analysis = await analyze_conversation_deep(conv, job_id, i, total_dm)
            analyzed_conversations.append(conv_analysis)
            overall_scores.append(conv_analysis.avg_severity)
            total_messages += conv_analysis.message_count
            if conv_analysis.risk_level in ["High","Critical"]:
                high_risk_count += 1
            JOBS[job_id]["result_partial"] = [r for r in JOBS[job_id].get("result_partial", [])]  # keep partials visible
            JOBS[job_id]["progress"] = round(10 + (i / max(1, total_dm)) * 50, 2)

        # comments
        comment_list = instagram_data.get('comments', [])
        for cd in comment_list:
            comments = cd.get('content', [])
            comment_messages = []
            if isinstance(comments, list):
                for comment in comments[:500]:
                    if isinstance(comment, dict):
                        comment_messages.append({
                            "sender_name": comment.get("author", comment.get("user", "Unknown")),
                            "content": comment.get("text", comment.get("comment", "")),
                            "timestamp": comment.get("created_at", "")
                        })
            if comment_messages:
                conv_obj = {"title":"Comments Activity", "content": comment_messages}
                conv_analysis = await analyze_conversation_deep(conv_obj, job_id, len(analyzed_conversations)+1, max(1, total_dm+len(comment_list)))
                conv_analysis.conversation_type = "Comments"
                analyzed_conversations.append(conv_analysis)
                overall_scores.append(conv_analysis.avg_severity)
                total_messages += conv_analysis.message_count
                if conv_analysis.risk_level in ["High","Critical"]:
                    high_risk_count += 1

        # posts
        posts = instagram_data.get('posts', [])
        if posts:
            all_post_texts = []
            for p in posts:
                for item in p.get("content", []):
                    if isinstance(item, dict):
                        text = item.get("caption") or item.get("text") or item.get("description") or ""
                    else:
                        text = str(item)
                    all_post_texts.append(text[:1000])
            if all_post_texts:
                JOBS[job_id]["message"] = "Analyzing posts..."
                JOBS[job_id]["progress"] = 80
                chunk_text = "\n".join(all_post_texts[:500])
                posts_result = await call_llm_for_chunk(chunk_text, "Posts Aggregate")
                posts_conv = ConversationAnalysis(
                    participant="Posts Activity",
                    conversation_type="Posts",
                    message_count=len(all_post_texts),
                    avg_severity=float(posts_result.get("overall_severity",0)),
                    avg_psychological_risk=float(posts_result.get("psychological_risk",0)),
                    max_severity=float(posts_result.get("overall_severity",0)),
                    risk_level=posts_result.get("risk_level","None"),
                    detected_patterns=posts_result.get("detected_patterns", []),
                    critical_messages=[]
                )
                analyzed_conversations.append(posts_conv)
                overall_scores.append(posts_conv.avg_severity)
                total_messages += posts_conv.message_count

        # stories
        stories = instagram_data.get('stories', [])
        if stories:
            all_story_texts = []
            for s in stories:
                for item in s.get("content", []):
                    if isinstance(item, dict):
                        text = item.get("caption") or item.get("text") or ""
                    else:
                        text = str(item)
                    all_story_texts.append(text[:1000])
            if all_story_texts:
                JOBS[job_id]["message"] = "Analyzing stories..."
                JOBS[job_id]["progress"] = 85
                chunk_text = "\n".join(all_story_texts[:500])
                story_result = await call_llm_for_chunk(chunk_text, "Stories Aggregate")
                story_conv = ConversationAnalysis(
                    participant="Stories Activity",
                    conversation_type="Stories",
                    message_count=len(all_story_texts),
                    avg_severity=float(story_result.get("overall_severity",0)),
                    avg_psychological_risk=float(story_result.get("psychological_risk",0)),
                    max_severity=float(story_result.get("overall_severity",0)),
                    risk_level=story_result.get("risk_level","None"),
                    detected_patterns=story_result.get("detected_patterns", []),
                    critical_messages=[]
                )
                analyzed_conversations.append(story_conv)
                overall_scores.append(story_conv.avg_severity)
                total_messages += story_conv.message_count

        # category breakdown
        category_breakdown = {}
        if dm_list:
            avg_score = (sum(overall_scores)/len(overall_scores)) if overall_scores else 0.0
            cat_risk = "None"
            if avg_score >= 80: cat_risk = "Critical"
            elif avg_score >= 60: cat_risk = "High"
            elif avg_score >= 30: cat_risk = "Moderate"
            elif avg_score > 0: cat_risk = "Low"
            category_breakdown["Direct Messages"] = CategoryAnalysis(
                category="Direct Messages",
                item_count=len(dm_list),
                avg_severity=float(round(avg_score,2)),
                avg_psychological_risk=float(round(avg_score,2)),
                risk_level=cat_risk,
                detected_patterns=[],
                summary=f"Analyzed {len(analyzed_conversations)} activities with {total_messages} total items"
            )

        overall_risk = (sum(overall_scores)/len(overall_scores)) if overall_scores else 0.0
        if overall_risk > 70:
            recommendations = [
                "⚠️ IMMEDIATE ATTENTION REQUIRED - High-risk cyberbullying patterns detected",
                "Consider professional counseling or mental health support immediately",
                "Document all evidence and consider reporting to appropriate authorities",
                "Block/restrict access to high-risk contacts",
                "Review and strengthen privacy settings across all social media"
            ]
        elif overall_risk > 40:
            recommendations = [
                "Monitor communications closely and regularly",
                "Have open, supportive conversations about online safety",
                "Review privacy settings and contact lists",
                "Consider limiting screen time or social media access temporarily",
                "Educate about recognizing and reporting harmful behavior"
            ]
        else:
            recommendations = [
                "Continue regular monitoring of online activities",
                "Maintain open communication about online experiences",
                "Educate about digital citizenship and online safety",
                "Encourage reporting of any concerning behavior immediately",
                "Review privacy settings periodically"
            ]

        summary_parts = [
            f"Comprehensive Analysis Complete: Analyzed {len(analyzed_conversations)} items including {total_messages} messages",
            f"Overall Risk Level: {'Critical' if overall_risk > 80 else 'High' if overall_risk > 60 else 'Moderate' if overall_risk > 30 else 'Low'}",
            f"High-Risk Items Found: {high_risk_count}"
        ]

        result = AnalysisResult(
            overall_risk_score=round(overall_risk,2),
            total_conversations=len(analyzed_conversations),
            total_messages=total_messages,
            high_risk_conversations=high_risk_count,
            category_breakdown=category_breakdown,
            conversations=analyzed_conversations,
            summary=". ".join(summary_parts),
            recommendations=recommendations
        )

        JOBS[job_id]["status"] = "done"
        JOBS[job_id]["result"] = result.dict()
        JOBS[job_id]["progress"] = 100.0
        JOBS[job_id]["message"] = "Analysis complete"
        JOBS[job_id]["updated_at"] = datetime.now(timezone.utc).isoformat()
    except Exception as e:
        logger.exception("Analysis job failed")
        JOBS[job_id]["status"] = "error"
        JOBS[job_id]["message"] = f"Analysis failed: {str(e)}"
        JOBS[job_id]["progress"] = 100.0
        JOBS[job_id]["updated_at"] = datetime.now(timezone.utc).isoformat()
    finally:
        try:
            if zip_path.exists(): zip_path.unlink()
        except Exception:
            pass
        if temp_dir and temp_dir.exists():
            shutil.rmtree(temp_dir, ignore_errors=True)

# ---------- API endpoints ----------
@api_router.post("/analyze")
async def analyze_instagram_data(file: UploadFile = File(...), background_tasks: BackgroundTasks = None):
    if not file.filename.endswith('.zip'):
        raise HTTPException(status_code=400, detail="Please upload a ZIP file")
    content = await file.read()
    # enforce upload size limit
    size_mb = len(content) / (1024*1024)
    if size_mb > MAX_UPLOAD_MB:
        raise HTTPException(status_code=400, detail=f"Upload too large ({size_mb:.1f} MB). Limit: {MAX_UPLOAD_MB} MB")

    job_id = str(uuid.uuid4())
    tmp_dir = Path(tempfile.mkdtemp(prefix=f"upload_{job_id}_"))
    zip_path = tmp_dir / file.filename
    with open(zip_path, "wb") as f:
        f.write(content)

    JOBS[job_id] = {
        "status":"pending","progress":0.0,"message":"Queued",
        "result":None,"created_at":datetime.now(timezone.utc).isoformat(),
        "updated_at":datetime.now(timezone.utc).isoformat(),
        "result_partial": []
    }

    # schedule background analysis
    if background_tasks is None:
        # If BackgroundTasks not provided, run without background (unlikely)
        background_tasks = BackgroundTasks()
    background_tasks.add_task(background_run_analysis, job_id, zip_path)
    return JSONResponse({"job_id": job_id})

@api_router.get("/status/{job_id}")
async def job_status(job_id: str):
    job = JOBS.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return JSONResponse({
        "job_id": job_id,
        "status": job["status"],
        "progress": job.get("progress", 0.0),
        "message": job.get("message", ""),
        "created_at": job.get("created_at"),
        "updated_at": job.get("updated_at"),
        "has_result": bool(job.get("result") is not None)
    })

@api_router.get("/partial/{job_id}")
async def job_partial(job_id: str):
    job = JOBS.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return JSONResponse({
        "job_id": job_id,
        "status": job["status"],
        "progress": job.get("progress", 0.0),
        "message": job.get("message", ""),
        "result_partial": job.get("result_partial")
    })

@api_router.get("/result/{job_id}", response_model=AnalysisResult)
async def job_result(job_id: str):
    job = JOBS.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job.get("status") != "done" or not job.get("result"):
        raise HTTPException(status_code=400, detail="Result not ready")
    return job["result"]

@api_router.post("/export-pdf")
async def export_pdf(analysis_data: AnalysisResult):
    try:
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter,
                                rightMargin=72, leftMargin=72,
                                topMargin=72, bottomMargin=18)
        story = []
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle('CustomTitle', parent=styles['Heading1'], fontSize=24, textColor=colors.HexColor('#1a1a1a'), spaceAfter=30, alignment=TA_CENTER, fontName='Helvetica-Bold')
        heading_style = ParagraphStyle('CustomHeading', parent=styles['Heading2'], fontSize=16, textColor=colors.HexColor('#2563eb'), spaceAfter=12, spaceBefore=20, fontName='Helvetica-Bold')
        subheading_style = ParagraphStyle('CustomSubheading', parent=styles['Heading3'], fontSize=13, textColor=colors.HexColor('#1a1a1a'), spaceAfter=8, spaceBefore=12, fontName='Helvetica-Bold')

        story.append(Spacer(1, 50))
        story.append(Paragraph("Mental Health Risk Assessment Report", title_style))
        story.append(Paragraph("Cyberbullying Detection from Instagram Data", styles['Heading3']))
        story.append(Spacer(1, 12))
        story.append(Paragraph(f"Generated: {datetime.now(timezone.utc).strftime('%B %d, %Y at %H:%M UTC')}", styles['Normal']))
        story.append(Spacer(1, 40))

        story.append(Paragraph("Executive Summary", heading_style))
        story.append(Paragraph(analysis_data.summary, styles['BodyText']))
        story.append(Spacer(1, 20))

        story.append(Paragraph("Overall Risk Assessment", heading_style))
        stats_data = [
            ['Metric','Value','Status'],
            ['Overall Risk Score', f"{analysis_data.overall_risk_score}/100",
             'Critical' if analysis_data.overall_risk_score >= 80 else 'High' if analysis_data.overall_risk_score >= 60 else 'Moderate' if analysis_data.overall_risk_score >= 30 else 'Low'],
            ['Total Conversations Analyzed', str(analysis_data.total_conversations), ''],
            ['Total Messages Analyzed', str(analysis_data.total_messages), ''],
            ['High-Risk Items Detected', str(analysis_data.high_risk_conversations), 'Alert' if analysis_data.high_risk_conversations > 0 else 'Safe'],
            ['Safe Items', str(analysis_data.total_conversations - analysis_data.high_risk_conversations), '']
        ]
        stats_table = Table(stats_data, colWidths=[2.5*inch,2*inch,1.5*inch])
        stats_table.setStyle(TableStyle([
            ('BACKGROUND',(0,0),(-1,0),colors.HexColor('#2563eb')),
            ('TEXTCOLOR',(0,0),(-1,0),colors.whitesmoke),
            ('ALIGN',(0,0),(-1,-1),'LEFT'),
            ('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),
            ('FONTSIZE',(0,0),(-1,0),12),
            ('BOTTOMPADDING',(0,0),(-1,0),12),
            ('BACKGROUND',(0,1),(-1,-1),colors.HexColor('#f0f4f8')),
            ('GRID',(0,0),(-1,-1),1,colors.grey),
            ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white, colors.HexColor('#f8fafc')])
        ]))
        story.append(stats_table)
        story.append(Spacer(1,25))

        if analysis_data.category_breakdown:
            story.append(Paragraph("Activity Category Breakdown", heading_style))
            category_data = [['Category','Items Analyzed','Risk Level','Summary']]
            for cat_name, cat_info in analysis_data.category_breakdown.items():
                category_data.append([cat_name, str(cat_info.item_count), cat_info.risk_level, cat_info.summary[:80] + '...' if len(cat_info.summary) > 80 else cat_info.summary])
            category_table = Table(category_data, colWidths=[1.2*inch,1*inch,0.9*inch,2.9*inch])
            category_table.setStyle(TableStyle([
                ('BACKGROUND',(0,0),(-1,0),colors.HexColor('#2563eb')),
                ('TEXTCOLOR',(0,0),(-1,0),colors.whitesmoke),
                ('ALIGN',(0,0),(-1,-1),'LEFT'),
                ('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),
                ('FONTSIZE',(0,0),(-1,-1),9),
                ('BOTTOMPADDING',(0,0),(-1,0),12),
                ('BACKGROUND',(0,1),(-1,-1),colors.HexColor('#f0f4f8')),
                ('GRID',(0,0),(-1,-1),1,colors.grey),
                ('VALIGN',(0,0),(-1,-1),'TOP')
            ]))
            story.append(category_table)
            story.append(Spacer(1,25))

        story.append(Paragraph("Recommendations", heading_style))
        for i, rec in enumerate(analysis_data.recommendations,1):
            story.append(Paragraph(f"<b>{i}.</b> {rec}", styles['BodyText']))
            story.append(Spacer(1,8))
        story.append(PageBreak())

        story.append(Paragraph("Detailed Conversation & Activity Analysis", heading_style))
        story.append(Spacer(1,12))
        for idx, conv in enumerate(analysis_data.conversations,1):
            story.append(Paragraph(f"{idx}. {conv.participant}", subheading_style))
            conv_details = [
                ['Attribute','Value'],
                ['Type', conv.conversation_type],
                ['Risk Level', conv.risk_level],
                ['Severity Score', f"{conv.avg_severity:.1f}/100"],
                ['Psychological Risk', f"{conv.avg_psychological_risk:.1f}/100"],
                ['Total Items', str(conv.message_count)]
            ]
            conv_table = Table(conv_details, colWidths=[2*inch,3*inch])
            conv_table.setStyle(TableStyle([
                ('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e8eef5')),
                ('ALIGN',(0,0),(-1,-1),'LEFT'),
                ('FONTNAME',(0,0),(0,-1),'Helvetica-Bold'),
                ('FONTSIZE',(0,0),(-1,-1),10),
                ('GRID',(0,0),(-1,-1),0.5,colors.grey),
                ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#fafafa')])
            ]))
            story.append(conv_table)
            story.append(Spacer(1,10))
            if getattr(conv,'detected_patterns', None):
                story.append(Paragraph("<b>Detected Patterns:</b>", styles['BodyText']))
                patterns_text = ", ".join(conv.detected_patterns[:10])
                story.append(Paragraph(patterns_text, styles['BodyText']))
                story.append(Spacer(1,8))
            if getattr(conv,'critical_messages', None):
                story.append(Paragraph("<b>Critical Messages/Content:</b>", styles['BodyText']))
                for i2, msg in enumerate(conv.critical_messages[:5],1):
                    msg_text = f"<i>{i2}. [{msg.get('sender','Unknown')}]:</i> {msg.get('text','N/A')[:150]}"
                    story.append(Paragraph(msg_text, styles['BodyText']))
                    story.append(Spacer(1,5))
            story.append(Spacer(1,15))
            if idx % 3 == 0 and idx < len(analysis_data.conversations):
                story.append(PageBreak())

        story.append(PageBreak())
        story.append(Spacer(1,100))
        story.append(Paragraph("Important Disclaimer", heading_style))
        story.append(Paragraph(
            "This analysis is provided for educational and monitoring purposes only. "
            "It uses AI-powered detection which may not catch all instances of harmful behavior. "
            "For serious concerns about mental health or safety, please consult qualified professionals.",
            styles['BodyText']
        ))
        doc.build(story)
        buffer.seek(0)
        return StreamingResponse(buffer, media_type="application/pdf", headers={"Content-Disposition": f"attachment; filename=cyberbullying_report_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.pdf"})
    except Exception as e:
        logger.exception("PDF generation error")
        raise HTTPException(status_code=500, detail=f"PDF generation failed: {str(e)}")

@api_router.get("/")
async def root():
    return {"message":"Cyberbullying Detection API","status":"active"}

app.include_router(api_router)
