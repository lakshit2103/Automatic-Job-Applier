import asyncio
import os
import platform
import json
import re
from dotenv import load_dotenv
from browser_use import Agent, ChatGoogle

load_dotenv()

# Windows fix for asyncio
if platform.system() == "Windows":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())


async def search_jobs_async(query: str):
    """
    Run the browser-use Agent and extract job listings.
    """
    llm = ChatGoogle(model=os.getenv("GEMINI_MODEL", "gemini-flash-latest"))

    email = os.getenv("LINKEDIN_EMAIL", "")
    password = os.getenv("LINKEDIN_PASSWORD", "")

    task = f"""
    Follow these steps:
    1. Go to https://www.linkedin.com/login
    2. Log in: {email} / {password}
    3. Go to https://www.linkedin.com/jobs
    4. Search: "{query}"
    5. Collect 5-10 unique jobs and return ONLY this JSON array:
    
    [{{"job_title":"Title","company":"Company","location":"Location","job_link":"URL","short_description":"Job Description in optimize form and concise way "}}]
    
    Return ONLY the JSON array, nothing else.
    - Do NOT include duplicates.
    - Do NOT repeat the same company/job title combination.
    - Return ONLY a valid JSON array — no extra text, markdown, or commentary.
    """

    agent = Agent(task=task, llm=llm)
    result = await agent.run()

    # Extract text from result
    result_text = extract_text_from_result(result)
    print(f"\n{'='*50}")
    print(f"Raw result (first 500 chars):\n{result_text[:500]}")
    print(f"{'='*50}\n")
    
    # Parse the JSON
    jobs = parse_jobs_from_text(result_text)

    if jobs:
        # ✅ Remove duplicates and limit count
        jobs = deduplicate_jobs(jobs)
        jobs = jobs[:10]  # keep only top 10
        print(f"✅ Successfully parsed {len(jobs)} unique jobs")
        return jobs
    else:
        print("❌ Failed to parse jobs")
        return [{"error": "Failed to parse jobs", "raw_output": result_text[:1000]}]



def extract_text_from_result(result):
    """Extract text from browser-use result object."""
    # Method 1: Check history for extracted content
    if hasattr(result, 'history') and result.history:
        for item in reversed(result.history):
            # Look for extracted_content
            if hasattr(item, 'extracted_content') and item.extracted_content:
                text = str(item.extracted_content)
                if '[{' in text:  # Likely contains JSON
                    return text
            
            # Look for long_term_memory
            if hasattr(item, 'long_term_memory') and item.long_term_memory:
                text = str(item.long_term_memory)
                if '[{' in text:
                    return text
    
    # Method 2: Convert entire result to string
    return str(result)


def parse_jobs_from_text(text):
    """Parse job listings from text using multiple strategies."""
    text = text.strip()

    # Strategy 1: Direct JSON parse
    if text.startswith('['):
        try:
            jobs = json.loads(text)
            return jobs
        except json.JSONDecodeError:
            pass

    # Strategy 2: Extract JSON array manually
    try:
        start_idx = text.find('[{')
        if start_idx == -1:
            start_idx = text.find('[')
        end_idx = text.rfind('}]')
        if end_idx == -1:
            end_idx = text.rfind(']')
        else:
            end_idx += 1
        if start_idx != -1 and end_idx > start_idx:
            json_text = text[start_idx:end_idx+1]
            json_text = json_text.replace('\n', ' ')
            json_text = re.sub(r'\s+', ' ', json_text)
            return json.loads(json_text)
    except Exception:
        pass

    # Strategy 3: Regex fallback
    try:
        pattern = r'\{[^{}]*"job_title"[^{}]*\}'
        matches = re.findall(pattern, text)
        jobs = []
        for match in matches:
            try:
                job = json.loads(match)
                jobs.append(job)
            except:
                continue
        if jobs:
            return jobs
    except Exception:
        pass

    return None


def deduplicate_jobs(jobs):
    """Remove duplicate jobs (by link or title+company+location)."""
    seen = set()
    unique_jobs = []
    for job in jobs:
        if not isinstance(job, dict):
            continue

        key = (
            job.get("job_link")
            or f"{job.get('job_title','').strip().lower()}_{job.get('company','').strip().lower()}_{job.get('location','').strip().lower()}"
        )
        if key not in seen:
            seen.add(key)
            unique_jobs.append(job)
    return unique_jobs


def search_jobs_sync(query: str):
    """Run async search in Streamlit safely."""
    try:
        return asyncio.run(search_jobs_async(query))
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        return loop.run_until_complete(search_jobs_async(query))