# 🧠 Cyberbullying Risk Analyzer for Mental Health Safety

![Python](https://img.shields.io/badge/Python-3.9%2B-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-Framework-success)
![React](https://img.shields.io/badge/Frontend-React.js-61DAFB?logo=react)
![OpenAI](https://img.shields.io/badge/OpenAI-GPT--4o-orange)
![License](https://img.shields.io/badge/License-MIT-yellow)

> 🚀 **AI-powered tool to detect cyberbullying and assess mental health risks from social media interactions.**

---

## 📖 Overview

The **Cyberbullying Risk Analyzer** is an intelligent, AI-driven web application that analyzes **Instagram data exports (ZIP)** to identify **cyberbullying patterns**, **psychological manipulation**, and **emotional distress indicators** in messages, posts, and comments.

It uses **OpenAI GPT-4o** to deeply interpret text context and generate a **comprehensive PDF report** that includes:
- Severity and risk analysis  
- Psychological health indicators  
- Pattern detection (harassment, manipulation, gaslighting)  
- AI-generated recommendations for mental well-being  

> 🧩 This project supports mental health professionals, educators, and individuals in identifying early signs of digital abuse and emotional risk.

---

## ✨ Features

- 🧠 **AI-Powered Risk Analysis** using GPT-4o  
- 📊 **Comprehensive PDF Report** generation with insights  
- 🗂 **Scans Multiple Categories** – DMs, comments, posts, and stories  
- ⚡ **Asynchronous LLM Processing** for faster analysis  
- 🧱 **Privacy-Focused Architecture** – No data stored in the cloud  
- 🌐 **Modern React Frontend** with intuitive UI and real-time progress display  

---

## 🧩 System Architecture

```
Frontend (React.js + Tailwind CSS)
        ↓
Axios API Requests
        ↓
Backend (FastAPI + Python)
        ↓
OpenAI GPT-4o Model
        ↓
AI Risk Analyzer & JSON Parser
        ↓
ReportLab PDF Report Generator
```

The system ensures concurrent message analysis, reduced latency, and fault tolerance with built-in rate-limiting handling.

---

## ⚙️ Tech Stack

### 🖥️ Frontend
- React.js  
- Tailwind CSS  
- Axios  
- JavaScript  

### ⚙️ Backend
- FastAPI  
- Python (3.9+)  
- Uvicorn  
- httpx + asyncio  
- dotenv  

### 🧠 AI & NLP
- OpenAI GPT-4o Model  
- Chunk-based analysis for contextual accuracy  

### 🧰 Libraries & Tools
- ReportLab (PDF generation)  
- Zipfile & tempfile (data extraction)  
- Logging, JSON parsing  
- Git, GitHub, Postman, VS Code  

---

## 🚀 How It Works

1. **Upload ZIP:** The user uploads their Instagram data export in `.zip` format.  
2. **Extraction & Parsing:** The backend extracts and scans all JSON files.  
3. **AI Analysis:** GPT-4o processes messages to assess:
   - Cyberbullying severity  
   - Psychological risk  
   - Manipulation & harmful intent  
4. **Report Generation:** A detailed **PDF** is generated summarizing:
   - Risk level breakdown  
   - High-risk users & detected phrases  
   - Personalized mental health recommendations  
5. **Visualization:** The results are displayed on a user-friendly dashboard.  

---

## 🧱 Installation & Setup

### 🔧 Prerequisites
- Python 3.9 or above  
- Node.js (v18+)  
- OpenAI API Key  

### 1️⃣ Clone the Repository
```bash
git clone https://github.com/<your-username>/cyberbullying-risk-analyzer.git
cd cyberbullying-risk-analyzer
```

### 2️⃣ Backend Setup
```bash
cd backend
python -m venv benv
benv\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file:
```env
OPENAI_API_KEY=your_openai_key_here
OPENAI_MODEL=gpt-4o
CORS_ORIGINS=*
```

Run the backend server:
```bash
uvicorn server:app --reload --port 8000
```

### 3️⃣ Frontend Setup
```bash
cd ../frontend
npm install
npm run dev
```

Visit → [http://localhost:5173](http://localhost:5173)

---

## 📊 Sample Output

### 🧩 Example PDF Report Includes:
- Overall Risk Score (0–100 scale)  
- Category-wise Breakdown (DMs, Posts, Comments, Stories)  
- Detected Patterns (Harassment, Gaslighting, Threats, etc.)  
- Critical Phrases Highlighted  
- Actionable Recommendations  

---

## 🎯 Project Objectives

- Detect and quantify **cyberbullying and emotional harm** in online communications.  
- Enhance **mental health safety** through AI-driven insights.  
- Develop a transparent and user-friendly **risk analysis report system**.  
- Ensure **data privacy and local execution**.  
- Support **digital safety awareness** among youth and organizations.  

---

## 🧩 Methodology Summary

1. **Data Collection:** Instagram JSON export data in ZIP format.  
2. **Data Preprocessing:** Extraction, filtering, and message structuring.  
3. **Analysis Engine:** LLM-based risk detection via GPT-4o.  
4. **Report Generation:** PDF summarizing results with key findings.  
5. **Testing & Evaluation:** Validated on anonymized social datasets.  

---

## 💡 Innovation & Novelty

- Integrates **Large Language Models (LLMs)** for deeper psychological interpretation.  
- Provides **AI-powered conversational context analysis** beyond keyword detection.  
- Generates **personalized risk reports** for emotional and behavioral profiling.  
- Offers **privacy-first processing**, ensuring no external data storage.  
- Addresses gaps in current detection tools that rely solely on rule-based filters.  

---

## 🔮 Future Enhancements

- 🌍 Integration with Discord, WhatsApp, and Twitter data  
- 📈 Interactive dashboard with emotion trend visualization  
- 🧩 Multi-language analysis and real-time chat protection  
- ☁️ Cloud version for scalable institutional use  
- 🧠 Research collaboration for mental health analytics  

---

## 🧠 Societal Impact

This project promotes **digital mental health awareness** by helping users and organizations identify **early warning signs of cyberbullying and psychological distress**. It contributes to creating safer digital spaces for youth and communities while empowering mental health professionals with AI-based insights.

---

## 👨‍💻 Author

**Name:** Vaishnavi Gumpally  
**Role:** Developer & Research Lead  
**Institution:** Woxsen University  
**Department:** B.Tech – Computer Science (Cybersecurity)  
**Capstone Title:** *AI-Powered Cyberbullying Risk Analyzer for Mental Health Safety*  

---

## 🛡️ License

This project is developed as part of an academic capstone and is licensed under the **MIT License**.

---

⭐ *If you found this project insightful, please give it a star on GitHub and support digital safety!* ⭐
