# Founder Finder Tool

Automated tool to identify company founders given a list of company names, built for Pack Ventures technical screening.

## How to Run

### Prerequisites
- Python 3.8 or higher
- Gemini API key 

### Quick Start

1. Create and activate virtual environment:
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set up environment variables:
```bash
# Copy the example file
cp .env.example .env

# Edit .env and add your API key
# GEMINI_API_KEY=your_api_key_here
```

4. Run the script:
```bash
python founder.py
```

**Note:** The `.env` file is already configured for this exercise. For production use, you would set your own API key.

### Output Files
- `founders.json` - Main output with founder names per company (matches spec format)
- `founders_detailed.json` - Additional details including full AI responses

## Approach

### Overview
This tool uses Google's Gemini AI with Google Search grounding to find accurate, up-to-date founder information from the web.

### Why Gemini Search?

After evaluating multiple approaches, Gemini Search with Google Search grounding was chosen for several key reasons:

1. **Better than Web Scraping (BeautifulSoup)**
   - Not all company websites list founder names prominently or consistently
   - Website structures vary greatly (no standard HTML patterns)
   - Many modern sites use JavaScript rendering, making scraping complex
   - Some sites block automated scrapers or require authentication
   - **Gemini Search** automatically finds information across multiple sources (LinkedIn, Crunchbase, news articles, company pages)

2. **Better than Google Custom Search API**
   - Raw Google search results require complex regex parsing to extract names
   - Results often contain noise (news articles, social media, unrelated people)
   - Need to build custom NLP logic to identify which text contains founder names
   - Difficult to distinguish founders from investors, advisors, or employees
   - **Gemini Search** understands context and returns structured, clean data

3. **Gemini's Key Advantages**
   - **Natural language understanding**: Interprets "founder" vs "investor" vs "CEO"
   - **Structured output**: Returns properly formatted JSON responses
   - **Multiple source validation**: Cross-references information automatically
   - **Context awareness**: Uses company URL to disambiguate (e.g., "Meta" the VR company vs other companies named Meta)
   - **Current data**: Search grounding provides up-to-date information

4. **Query Strategy: Name + URL**
   - Providing both company name AND URL improves accuracy significantly
   - URLs help disambiguate companies with common names (e.g., "Kernel", "Apple", "Meta")
   - Gemini can verify the company identity before searching for founders
   - Example: "Kernel (https://onkernel.com/)" vs "Kernel (https://kernel.com/)" are different companies

### Technical Approach

1. **Input Processing**
   - Reads company names with URLs from `companies.txt`
   - Extracts clean company names for JSON output keys
   - Uses full company line (with URL) for more accurate searches

2. **AI-Powered Search**
   - Uses Gemini 2.5 Flash model with Google Search grounding
   - Sends structured queries requesting JSON responses
   - Temperature set to 1.0 for better search diversity
   - 180-second timeout to handle complex searches

3. **Response Parsing**
   - Extracts founder names from JSON structure: `{"founders": ["Name 1", "Name 2"]}`
   - Returns empty array `[]` if JSON parsing fails (per spec requirement)
   - Filters to include only founders/co-founders (excludes investors, advisors)

4. **Error Handling & Reliability**
   - Comprehensive logging for debugging
   - Separate handling for different timeout types
   - 2-second delay between requests to avoid rate limiting
   - Returns empty array `[]` when no founders found

### Key Assumptions

- **Company URLs are helpful but optional**: URLs help disambiguate companies with common names (e.g., "Meta", "Apple")
- **AI search provides current data**: Gemini's search grounding accesses real-time web data
- **Founder definition**: We target current founders/co-founders as listed on official sources (company websites, LinkedIn, Crunchbase)
- **Name format**: Expecting full names in "First Last" format
- **Single source of truth**: Prioritizing official company information over secondary sources

## Future Improvements

With more time, I would add:

1. **Caching & Resume Capability** - Cache API responses and save progress incrementally to avoid re-querying and enable resumption after failures

2. **Cross-Source Validation** - Verify founder information across multiple sources (LinkedIn API, Crunchbase, company websites) to improve accuracy

3. **Better Performance** - Add concurrent processing, exponential backoff for rate limits, and progress bars for large datasets

4. **Data Enrichment** - Include founder roles (CEO, CTO), LinkedIn profiles, and company stage information

5. **Smarter Error Handling** - Retry with alternative query formulations and fallback to other APIs when Gemini fails

## Dependencies

- `google-genai` - Google Gemini AI SDK
- `httpx` - Async HTTP client
- `python-dotenv` - Environment variable management
- Standard library: `asyncio`, `json`, `re`, `logging`, `os`

## Project Structure

```
.
├── founder.py              # Main script
├── companies.txt           # Input: company names with URLs
├── founders.json           # Output: founder names (spec format)
├── founders_detailed.json  # Output: detailed results with responses
├── requirements.txt        # Python dependencies
├── .env.example           # Template for environment variables
└── README.md              # This file
```

## Time Spent

Approximately 2 hours on:
- Initial research and API exploration (20 min)
- Core implementation (60 min)
- Testing and debugging (20 min)
- Documentation and cleanup (20 min)

## License

