#!/usr/bin/env python3
"""
Founder Finder Tool for Pack Ventures

This tool automatically identifies company founders given a list of company names.

Approach:
---------
1. Uses Google's Gemini AI with Google Search grounding to find up-to-date founder information
2. Reads company names (with URLs) from companies.txt
3. For each company, sends a query to Gemini requesting founder names in JSON format
4. Parses the response to extract founder/co-founder names only (excludes investors, advisors)
5. Outputs results to founders.json in the specified format

Key Assumptions:
----------------
- Company URLs help identify the correct company (avoids ambiguity)
- Gemini's search grounding provides recent, accurate founder information
- Founders are current founders listed on official sources (company websites, LinkedIn, etc.)
- JSON format request ensures consistent, parseable responses
- Empty list returned if no founders found (per spec requirement)
"""

import asyncio
import json
import re
import logging
import httpx
import os
from dotenv import load_dotenv
from google import genai
from google.genai.types import Tool, GoogleSearch, GenerateContentConfig, HttpOptions

# Load environment variables from .env file
load_dotenv()

# Setup logging for debugging and monitoring
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Gemini API key - loaded from environment variable
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')

if not GEMINI_API_KEY:
    raise ValueError("GEMINI_API_KEY not found. Please set it in .env file or environment variables.")


def extract_company_name(company_line: str) -> str:
    """Extract company name from line like 'Company Name (https://url.com/)'"""
    match = re.match(r'^([^(]+)\s*\(', company_line)
    if match:
        return match.group(1).strip()
    return company_line.strip()


def parse_founders_from_json(response_text: str) -> list[str]:
    """
    Extract founder names from Gemini JSON response.
    
    Expects response format: {"founders": ["Name 1", "Name 2"]}
    Returns empty list if JSON parsing fails.
    """
    try:
        # Find and parse JSON in the response
        json_match = re.search(r'\{.*?\}', response_text, re.DOTALL)
        if json_match:
            data = json.loads(json_match.group())
            founders = data.get('founders', [])
            if isinstance(founders, list):
                return [name.strip() for name in founders if name.strip()]
    except json.JSONDecodeError:
        logger.warning("Failed to parse JSON from response")
    
    return []  # Return empty list if parsing fails


async def search_company_founders(company_line: str, api_key: str) -> tuple[str, list[str], str]:
    """
    Search for founders of a specific company using Gemini with Google Search grounding.
    
    Approach:
    1. Send query to Gemini AI with Google Search enabled
    2. Request structured JSON response
    3. Parse founder names from JSON
    4. Return only actual founders/co-founders (not investors or advisors)
    
    Args:
        company_line: Company name with optional URL, e.g., "Airbnb (https://www.airbnb.com/)"
        api_key: Gemini API key
        
    Returns:
        Tuple of (company_line, list of founder names, full response text)
    """
    logger.info(f"Searching: {company_line}")
    
    # Create query with explicit JSON format instruction
    query = f"""Who are the founders of {company_line}?

IMPORTANT: You MUST respond with ONLY this exact JSON format, nothing else:
{{"founders": ["Full Name 1", "Full Name 2"]}}

Include only the actual founders/co-founders, not investors or advisors.
Do not add any explanatory text before or after the JSON."""
    
    try:
        logger.info(f"Performing web search for: {company_line}")
        
        client = genai.Client(
            api_key=api_key,
            http_options=HttpOptions(
                api_version="v1beta",
                timeout=180000,
            ),
        )

        response = await client.aio.models.generate_content(
            model="gemini-2.5-flash",
            contents=query,
            config=GenerateContentConfig(
                temperature=1.0,
                tools=[Tool(google_search=GoogleSearch())],
            ),
        )

        if not response.text:
            logger.warning(f"No response returned for {company_line}")
            print(f" No results for {company_line}")
            return (company_line, [], "")

        logger.info(f"Got response for {company_line}: {response.text[:100]}...")
        
        founders = parse_founders_from_json(response.text)
        
        if founders:
            logger.info(f"Found {len(founders)} founder(s) for {company_line}: {founders}")
            print(f"Found: {', '.join(founders)}")
        else:
            logger.warning(f"No founders parsed from response for {company_line}")
            print(f"No founders found")
        
        return (company_line, founders, response.text)
        
    except httpx.ReadTimeout:
        logger.error(f"Read timeout for {company_line}")
        print(f"Timeout searching {company_line}")
        return (company_line, [], "")
    except httpx.ConnectTimeout:
        logger.error(f"Connection timeout for {company_line}")
        print(f"Connection timeout for {company_line}")
        return (company_line, [], "")
    except Exception as e:
        logger.error(f"Error searching {company_line}: {type(e).__name__}: {str(e)}")
        print(f"Error: {type(e).__name__}")
        return (company_line, [], "")


async def main():
    """Main function to search for founders and save to JSON"""
    
    logger.info("Starting founder search script")
    
    # Read companies from file
    with open('companies.txt', 'r', encoding='utf-8') as f:
        companies = [line.strip() for line in f if line.strip()]
    
    logger.info(f"Loaded {len(companies)} companies from companies.txt")
    
    print("=" * 80)
    print(f"Searching for founders of {len(companies)} companies")
    print("=" * 80 + "\n")
    
    founders_dict = {}
    detailed_results = {}
    successful_searches = 0
    failed_searches = 0
    
    # Verify API key is set (should never fail due to check at module level)
    assert GEMINI_API_KEY is not None, "GEMINI_API_KEY must be set"
    
    # Process each company
    for idx, company_line in enumerate(companies, 1):
        logger.info(f"Processing {idx}/{len(companies)}: {company_line}")
        
        # Extract clean company name for JSON key
        company_name = extract_company_name(company_line)
        
        # Search for founders
        _, founders, full_text = await search_company_founders(
            company_line, 
            GEMINI_API_KEY
        )
        
        if founders:
            successful_searches += 1
        else:
            failed_searches += 1
        
        # Use clean company name as key (per spec requirement)
        founders_dict[company_name] = founders
        detailed_results[company_name] = {
            "company_line": company_line,
            "founders": founders,
            "full_response": full_text
        }
        
        # Delay to avoid rate limiting
        logger.info(f"Waiting 2 seconds before next request...")
        await asyncio.sleep(2)
    
    # Save results
    logger.info("Saving results to JSON files...")
    
    with open('founders.json', 'w', encoding='utf-8') as f:
        json.dump(founders_dict, f, indent=2, ensure_ascii=False)
    
    with open('founders_detailed.json', 'w', encoding='utf-8') as f:
        json.dump(detailed_results, f, indent=2, ensure_ascii=False)
    
    logger.info("Results saved successfully")
    
    print("\n" + "=" * 80)
    print("RESULTS SAVED:")
    print("=" * 80)
    print("✓ founders.json - Founders list")
    print("✓ founders_detailed.json - Detailed results")
    
    print("\n" + "=" * 80)
    print("STATISTICS:")
    print("=" * 80)
    print(f"Total companies: {len(companies)}")
    print(f"Successful: {successful_searches}")
    print(f"Failed: {failed_searches}")
    print(f"Success rate: {(successful_searches/len(companies)*100):.1f}%")
    
    print("\n" + "=" * 80)
    print("SUMMARY:")
    print("=" * 80)
    
    for company, founders in founders_dict.items():
        if founders:
            print(f"{company}: {founders}")
        else:
            print(f"{company}: No founders found")
    
    logger.info(f"Script completed. {successful_searches}/{len(companies)} successful searches")


if __name__ == "__main__":
    asyncio.run(main())
