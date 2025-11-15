import asyncio
import os
import platform
from dotenv import load_dotenv
from browser_use import Agent, ChatGoogle
import json

load_dotenv()

# Windows fix for asyncio
if platform.system() == "Windows":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())


async def apply_to_job_async(
    job_link: str,
    job_title: str,
    company: str,
    job_description: str,
    user_info: dict,
    resume_path: str = None
):
    """
    Apply to a job using browser automation with AI assistance.
    
    Args:
        job_link: URL of the job posting
        job_title: Title of the job
        company: Company name
        job_description: Job description for context
        user_info: Dict with user details (name, email, phone, experience, etc.)
        resume_path: Path to resume file to upload
    
    Returns:
        dict: Application result with success status and message
    """
    llm = ChatGoogle(model=os.getenv("GEMINI_MODEL", "gemini-flash-latest"))

    # Prepare user information for the agent
    user_details = f"""
User Information:
- Full Name: {user_info.get('name', '')}
- Email: {user_info.get('email', '')}
- Phone: {user_info.get('phone', '')}
- Years of Experience: {user_info.get('experience', '')}
- Current Location: {user_info.get('location', '')}
- LinkedIn Profile: {user_info.get('linkedin', 'N/A')}
- Portfolio/Website: {user_info.get('portfolio', 'N/A')}
- Additional Info: {user_info.get('additional_info', '')}
"""

    # Create the task for the agent
    task = f"""
You are a job application assistant helping to apply for this job:

Job Title: {job_title}
Company: {company}
Job Link: {job_link}

Job Description Summary:
{job_description[:500]}...

{user_details}

Your task:
1. Navigate to the job link: {job_link}
2. Click on "Apply" or "Easy Apply" button
3. Fill out the application form with the user's information provided above
4. For standard fields (name, email, phone, experience), use the exact information provided
5. For custom questions or essay questions, use AI to generate professional responses based on:
   - The job description
   - The user's experience and background
   - Best practices for job applications
6. If asked for a resume and a path is provided, upload it
7. Review the application before submitting
8. Submit the application

IMPORTANT GUIDELINES:
- Always double-check information before submitting
- If you encounter a captcha or security check, pause and report it
- If the application requires information not provided, make reasonable professional assumptions based on context
- For "Why do you want to work here?" type questions, reference the company and job description
- Keep responses concise and professional (2-3 sentences for short answers, 1 paragraph for longer ones)
- If LinkedIn login is required, use: {os.getenv('LINKEDIN_EMAIL', '')} / {os.getenv('LINKEDIN_PASSWORD', '')}
- If asking for signing in with Google, use this credentials  to sign in {os.getenv('LINKEDIN_EMAIL', '')} / {os.getenv('Email_Password', '')}
Return a summary of:
- Whether the application was submitted successfully
- Any issues encountered
- Fields that were filled out
- If not able to apply , exit the process gracefully and tell the reason why. 
"""

    try:
        agent = Agent(task=task, llm=llm)
        result = await agent.run()

        # Extract the result
        result_text = extract_result_text(result)
        
        return {
            "success": True,
            "job_title": job_title,
            "company": company,
            "message": "Application submitted successfully",
            "details": result_text
        }
    except Exception as e:
        return {
            "success": False,
            "job_title": job_title,
            "company": company,
            "message": f"Application failed: {str(e)}",
            "details": str(e)
        }


async def apply_to_multiple_jobs_async(jobs: list, user_info: dict, resume_path: str = None):
    """
    Apply to multiple jobs sequentially.
    
    Args:
        jobs: List of job dicts with job_link, job_title, company, short_description
        user_info: User information dict
        resume_path: Path to resume file
    
    Returns:
        list: Results for each application
    """
    results = []
    
    for idx, job in enumerate(jobs, 1):
        print(f"\n{'='*60}")
        print(f"Applying to job {idx}/{len(jobs)}: {job.get('job_title', 'Unknown')}")
        print(f"{'='*60}\n")
        
        result = await apply_to_job_async(
            job_link=job.get('job_link', ''),
            job_title=job.get('job_title', ''),
            company=job.get('company', ''),
            job_description=job.get('short_description', ''),
            user_info=user_info,
            resume_path=resume_path
        )
        
        results.append(result)
        
        # Add delay between applications to avoid rate limiting
        if idx < len(jobs):
            print(f"\nWaiting 30 seconds before next application...")
            await asyncio.sleep(30)
    
    return results


def extract_result_text(result):
    """Extract text from browser-use result."""
    try:
        if hasattr(result, 'final_result'):
            return str(result.final_result())
        elif hasattr(result, 'history') and result.history:
            # Get last meaningful output
            for item in reversed(result.history):
                if hasattr(item, 'extracted_content') and item.extracted_content:
                    return str(item.extracted_content)
            return str(result.history[-1])
        return str(result)
    except:
        return str(result)


def apply_to_job_sync(job_link: str, job_title: str, company: str, 
                      job_description: str, user_info: dict, resume_path: str = None):
    """Synchronous wrapper for single job application."""
    try:
        return asyncio.run(apply_to_job_async(
            job_link, job_title, company, job_description, user_info, resume_path
        ))
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        return loop.run_until_complete(apply_to_job_async(
            job_link, job_title, company, job_description, user_info, resume_path
        ))


def apply_to_multiple_jobs_sync(jobs: list, user_info: dict, resume_path: str = None):
    """Synchronous wrapper for multiple job applications."""
    try:
        return asyncio.run(apply_to_multiple_jobs_async(jobs, user_info, resume_path))
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        return loop.run_until_complete(apply_to_multiple_jobs_async(jobs, user_info, resume_path))