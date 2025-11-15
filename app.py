import asyncio
import platform

# ✅ Fix for Windows event loop issue with asyncio
if platform.system() == "Windows":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

import streamlit as st
import tempfile
import os
from chains.job_chain import get_job_query_chain
from chains.resume_agents import resume_graph 
from automation.browser_jobs import search_jobs_sync
from automation.apply_jobs import apply_to_job_sync, apply_to_multiple_jobs_sync

st.set_page_config(page_title="AI Job Finder & Resume Enhancer", layout="wide")

st.title("💼 AI Job Application Assistant")

# Initialize session state for storing found jobs
if 'found_jobs' not in st.session_state:
    st.session_state.found_jobs = []

tab1, tab2, tab3 = st.tabs(["🔍 Job Search", "🤖 Apply to Jobs", "📄 Resume Enhancer"])

# --- JOB SEARCH TAB ---
with tab1:
    st.subheader("Find jobs with AI-powered browser automation 🌐")
    query = st.text_input("Enter job query (e.g. 'remote data scientist in India, salary above 8LPA')")
    
    if st.button("Find Jobs", type="primary"):
        with st.spinner("Analyzing and searching jobs..."):
            try:
                # Parse the query first
                parsed_query = get_job_query_chain().invoke({"query": query})
                st.write("**Parsed Query:**")
                st.json(parsed_query)

                # Search for jobs
                search_text = f"{parsed_query}"
                jobs = search_jobs_sync(search_text)

                # Display results
                if isinstance(jobs, list) and jobs:
                    # Check if there was an error
                    if jobs[0].get("error"):
                        st.error(f"❌ {jobs[0].get('error')}")
                        with st.expander("🔍 See raw agent output for debugging"):
                            st.code(jobs[0].get("raw_output", "No output available"), language="text")
                    else:
                        # Successfully got jobs - store them in session state
                        st.session_state.found_jobs = jobs
                        st.success(f"✅ Found {len(jobs)} job listings!")
                        
                        for idx, job in enumerate(jobs, 1):
                            with st.container():
                                col1, col2 = st.columns([3, 1])
                                
                                with col1:
                                    st.markdown(f"### {idx}. {job.get('job_title', 'N/A')}")
                                    st.markdown(f"**🏢 Company:** {job.get('company', 'N/A')}")
                                    st.markdown(f"**📍 Location:** {job.get('location', 'N/A')}")
                                    
                                    if job.get('short_description'):
                                        with st.expander("📋 Job Description"):
                                            st.write(job['short_description'])
                                
                                with col2:
                                    if job.get('job_link'):
                                        st.link_button("🔗 View Job", job['job_link'], use_container_width=True)
                                
                                st.divider()
                        
                        st.info("💡 Go to the 'Apply to Jobs' tab to automatically apply to these positions!")
                else:
                    st.warning("⚠️ No jobs found. Try a different query.")
            except Exception as e:
                st.error(f"❌ Error: {str(e)}")
                st.exception(e)

# --- APPLY TO JOBS TAB ---
with tab2:
    st.subheader("🤖 Automated Job Application")
    
    if not st.session_state.found_jobs:
        st.warning("⚠️ No jobs found yet. Please search for jobs in the 'Job Search' tab first.")
        st.info("Once you find jobs, come back here to apply automatically!")
    else:
        st.success(f"✅ {len(st.session_state.found_jobs)} jobs ready for application")
        
        # Show found jobs with checkboxes
        st.markdown("### Select jobs to apply to:")
        
        selected_jobs = []
        for idx, job in enumerate(st.session_state.found_jobs):
            col1, col2 = st.columns([1, 4])
            with col1:
                is_selected = st.checkbox(
                    "Select",
                    key=f"job_{idx}",
                    value=True
                )
            with col2:
                st.markdown(f"**{job.get('job_title', 'N/A')}** at {job.get('company', 'N/A')}")
            
            if is_selected:
                selected_jobs.append(job)
        
        st.divider()
        
        # User information form
        st.markdown("### 👤 Your Information")
        
        col1, col2 = st.columns(2)
        
        with col1:
            name = st.text_input("Full Name *", placeholder="John Doe")
            email = st.text_input("Email *", placeholder="john.doe@email.com")
            phone = st.text_input("Phone Number *", placeholder="+1 234 567 8900")
            experience = st.number_input("Years of Experience *", min_value=0, max_value=50, value=2)
        
        with col2:
            location = st.text_input("Current Location", placeholder="New York, USA")
            linkedin = st.text_input("LinkedIn Profile", placeholder="https://linkedin.com/in/johndoe")
            portfolio = st.text_input("Portfolio/Website", placeholder="https://johndoe.com")
            
        additional_info = st.text_area(
            "Additional Information (Optional)",
            placeholder="Any additional details about yourself, key skills, achievements, or information that might help with custom questions...",
            height=100
        )
        
        # Resume upload
        st.markdown("### 📄 Resume Upload (Optional)")
        uploaded_resume = st.file_uploader(
            "Upload your resume (PDF)",
            type=["pdf"],
            help="This will be uploaded when the application requires it"
        )
        
        resume_path = None
        if uploaded_resume:
            # Save to temp file
            temp_resume = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
            temp_resume.write(uploaded_resume.read())
            temp_resume.flush()
            temp_resume.close()
            resume_path = temp_resume.name
            st.success(f"✅ Resume uploaded: {uploaded_resume.name}")
        
        st.divider()
        
        # Validate required fields
        required_filled = all([name, email, phone, experience is not None])
        
        if not required_filled:
            st.warning("⚠️ Please fill in all required fields (*)")
        
        if not selected_jobs:
            st.warning("⚠️ Please select at least one job to apply to")
        
        # Application buttons
        col1, col2, col3 = st.columns([2, 2, 1])
        
        with col1:
            apply_all = st.button(
                f"🚀 Apply to Selected Jobs ({len(selected_jobs)})",
                disabled=not (required_filled and selected_jobs),
                type="primary",
                use_container_width=True
            )
        
        with col2:
            if st.button("🔄 Clear All", use_container_width=True):
                st.session_state.found_jobs = []
                st.rerun()
        
        # Apply to jobs
        if apply_all:
            user_info = {
                'name': name,
                'email': email,
                'phone': phone,
                'experience': experience,
                'location': location,
                'linkedin': linkedin,
                'portfolio': portfolio,
                'additional_info': additional_info
            }
            
            with st.spinner(f"Applying to {len(selected_jobs)} jobs... This may take several minutes."):
                try:
                    # Show progress
                    progress_bar = st.progress(0)
                    status_container = st.empty()
                    
                    results = []
                    for idx, job in enumerate(selected_jobs):
                        status_container.info(f"🔄 Applying to: {job.get('job_title')} at {job.get('company')} ({idx+1}/{len(selected_jobs)})")
                        
                        result = apply_to_job_sync(
                            job_link=job.get('job_link', ''),
                            job_title=job.get('job_title', ''),
                            company=job.get('company', ''),
                            job_description=job.get('short_description', ''),
                            user_info=user_info,
                            resume_path=resume_path
                        )
                        
                        results.append(result)
                        progress_bar.progress((idx + 1) / len(selected_jobs))
                    
                    status_container.empty()
                    progress_bar.empty()
                    
                    # Display results
                    st.markdown("### 📊 Application Results")
                    
                    successful = sum(1 for r in results if r.get('success'))
                    failed = len(results) - successful
                    
                    col1, col2 = st.columns(2)
                    with col1:
                        st.metric("✅ Successful", successful)
                    with col2:
                        st.metric("❌ Failed", failed)
                    
                    st.divider()
                    
                    # Detailed results
                    for result in results:
                        with st.expander(
                            f"{'✅' if result.get('success') else '❌'} {result.get('job_title')} at {result.get('company')}"
                        ):
                            st.write(f"**Status:** {result.get('message')}")
                            if result.get('details'):
                                st.code(result.get('details')[:500])
                    
                    # Cleanup
                    if resume_path and os.path.exists(resume_path):
                        try:
                            os.unlink(resume_path)
                        except:
                            pass
                    
                except Exception as e:
                    st.error(f"❌ Error during application process: {str(e)}")
                    st.exception(e)

# --- RESUME ENHANCER TAB ---
with tab3:
    st.subheader("AI Resume Enhancement Pipeline 🤖")
    
    st.info("📋 This pipeline uses 4 AI agents: Reader → Enhancer → Feedback → PDF Formatter")

    uploaded_file = st.file_uploader("Upload your resume (PDF only)", type=["pdf"])

    if uploaded_file:
        st.success(f"✅ Uploaded: {uploaded_file.name} ({uploaded_file.size} bytes)")
        
        if st.button("🚀 Run Resume Enhancement", type="primary"):
            with st.spinner("Running 4-agent AI pipeline..."):
                try:
                    # Save uploaded file to a temporary path
                    temp = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
                    temp.write(uploaded_file.read())
                    temp.flush()
                    temp.close()

                    # Show progress
                    progress_bar = st.progress(0)
                    status_text = st.empty()
                    
                    status_text.text("📖 Step 1/4: Reading resume...")
                    progress_bar.progress(25)
                    
                    # Run the LangGraph pipeline with ALL required state keys
                    result = resume_graph.invoke({
                        "resume_path": temp.name,
                        "resume_text": "",
                        "enhanced_resume": "",
                        "feedback": "",
                        "formatted_pdf_path": ""
                    })
                    
                    status_text.text("✅ Pipeline completed!")
                    progress_bar.progress(100)

                    # Extract results
                    resume_text = result.get("resume_text", "")
                    enhanced_resume = result.get("enhanced_resume", "")
                    feedback_text = result.get("feedback", "")
                    formatted_pdf = result.get("formatted_pdf_path", "")

                    # Check for errors
                    if resume_text.startswith("❌") or resume_text.startswith("⚠️"):
                        st.error(resume_text)
                    elif enhanced_resume.startswith("❌"):
                        st.error(enhanced_resume)
                        with st.expander("📄 Original Resume Text"):
                            st.text(resume_text[:2000])
                    else:
                        # Display results in tabs
                        result_tabs = st.tabs(["✨ Enhanced Resume", "💬 AI Feedback", "📄 Original Text"])
                        
                        with result_tabs[0]:
                            st.markdown("### Enhanced Resume")
                            st.markdown(enhanced_resume)
                            
                        with result_tabs[1]:
                            st.markdown("### AI Feedback")
                            st.markdown(feedback_text)
                        
                        with result_tabs[2]:
                            st.markdown("### Original Resume Text")
                            with st.expander("Click to view"):
                                st.text(resume_text)

                        # Download button for PDF
                        if formatted_pdf and os.path.exists(formatted_pdf):
                            with open(formatted_pdf, "rb") as f:
                                st.download_button(
                                    label="📥 Download Enhanced Resume as PDF",
                                    data=f,
                                    file_name="Enhanced_Resume.pdf",
                                    mime="application/pdf",
                                    use_container_width=True,
                                    type="primary"
                                )
                        else:
                            st.warning("⚠️ PDF generation failed, but you can copy the enhanced text above")

                    # Cleanup temporary file
                    try:
                        os.unlink(temp.name)
                    except:
                        pass

                except Exception as e:
                    st.error(f"❌ Pipeline Error: {str(e)}")
                    st.exception(e)
                    
                    # Show debugging info
                    with st.expander("🔍 Debug Information"):
                        st.write("**Error Details:**")
                        st.code(str(e))
    else:
        st.info("👆 Upload a PDF resume to get started")

# Add footer with instructions
st.markdown("---")
st.markdown("""
### 💡 How to Use:
1. **Job Search**: Find jobs matching your criteria
2. **Apply to Jobs**: Select found jobs and fill in your details - AI will automatically apply
3. **Resume Enhancer**: Optimize your resume with AI before applying

### ⚠️ Important Notes:
- The AI will answer custom questions intelligently based on the job description
- Some applications may require manual verification (CAPTCHA, etc.)
- Applications are processed sequentially to avoid rate limiting
- Keep the browser window visible during the application process
""")