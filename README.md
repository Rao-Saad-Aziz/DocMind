# Cortex DocMind
Company documents se sawal poochho — jawab ke saath (document, page) citation. Jawab na mile to "I couldn't find this in your documents."
Role filter: intern / staff / hr / admin (confidential files intern ko kabhi nahi milti).
Role Login: Har role password-protected hai (login aur role switch dono par password zaroori hai).
Predefined defaults: `intern` -> `intern123`, `staff` -> `staff123`, `hr` -> `hr123`, `admin` -> `admin123` (Streamlit Secrets ya `.env` mein `ROLE_PASSWORD_INTERN`, `ROLE_PASSWORD_STAFF`, `ROLE_PASSWORD_HR`, `ROLE_PASSWORD_ADMIN` se change kar sakte hain).
Admin login ke baad sidebar mein **Change role passwords** se kisi bhi role ka password app ke andar se change ya default par reset kiya ja sakta hai (hashed form mein `data/docmind.db` mein save hota hai).

Stack: Streamlit + SQLite (BM25 search) + Groq LLM. Deploy: GitHub → Streamlit Community Cloud.

## Streamlit Secrets (Manage app → Settings → Secrets)
```
LLM_API_KEY = "gsk_...apni_nayi_key..."
UPLOAD_PASSWORD = "koi-password"

# Optional: OpenRouter fallback (jab Groq ki requests limit/429 hit ho jaye to auto-failover hoga)
OPENROUTER_API_KEY = "sk-or-v1-..."
# OPENROUTER_MODEL = "meta-llama/llama-3.3-70b-instruct"
```
Main file path: `app/demo.py`

## Gemini embeddings (optional, `src/` pipeline)
Bina koi package install kiye, hosted Gemini embeddings use kar sakte hain:
1. Free key lo: https://aistudio.google.com/apikey
2. `.env` (ya Streamlit Secrets) mein `GEMINI_API_KEY=...` daalo. Key milte hi provider automatically Gemini ho jata hai.
3. Ek dafa index banao: `python -m src.index`

Rate limit bachane ke liye: `EMBED_BATCH_SIZE=100` (ek request mein 100 texts), index baar-baar rebuild na karo, aur 429 aane par code khud backoff/retry karta hai. `EMBED_DIM=768` sirf vectors chhote rakhta hai (disk/memory). Embedding provider ya key badalne par ek dafa `python -m src.index` chalao — ye index ko naye model ke hisaab se dobara bana deta hai.

## Notes
- Documents `data/docs/` mein rakho (GitHub par) — har start par database mein load hote hain.
- Supported formats: **PDF, DOCX, XLSX, PPTX, TXT, MD, CSV, JSON, HTML, PNG, JPG/JPEG/JFIF, WEBP, BMP, TIFF, GIF**. Images ka text OCR (Tesseract) se nikalta hai — Streamlit Cloud par `packages.txt` ise install karta hai.
- Windows par local OCR ke liye Tesseract install karo: `winget install UB-Mannheim.TesseractOCR` (install ke baad app restart karo).
- App se upload hui files Streamlit Cloud par reboot ke baad chali jati hain (ephemeral); permanent rakhni hon to GitHub `data/docs` mein daalo.
- `data/docs/metadata.json`: {"file.pdf": {"department": "HR", "access": "public|internal|confidential"}}
- Evaluation: `python app/evaluate.py dev` (data/eval/questions.csv chahiye).
