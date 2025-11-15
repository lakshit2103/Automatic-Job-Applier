from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser
from dotenv import load_dotenv
import os

load_dotenv()

def get_job_query_chain():
    """
    Creates a LangChain chain that takes user input (job preferences)
    and turns it into a structured job search query.
    """

    template = """
    You are an intelligent assistant that helps users find job opportunities.
    Based on the following input, generate a clear and concise LinkedIn job search query.

    User Input: {query}

    Your Output should be a structured search query string, like:
    "remote data scientist in Canada salary above 10LPA"
    """

    prompt = PromptTemplate(
        input_variables=["query"],
        template=template
    )

    llm = ChatGoogleGenerativeAI(
        model="gemini-flash-latest",
        temperature=0.7
    )
    chain = prompt | llm | StrOutputParser()

    return chain
