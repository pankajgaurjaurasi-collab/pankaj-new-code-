import re
import pdfplumber

def process_email(email_content):
    """
    Parses the email content and returns a formatted broadcast schedule email.
    """
    
    # Initialize dictionary to store extracted data
    data = {
        "Company Name": None,
        "Date of Broadcast": None,
        "Station Name": None,
        "Main Timing details": None,
        "Bonus Timing details": None
    }

    # Helper function to extract value based on patterns
    def extract_value(patterns, text):
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
            if match:
                return match.group(1).strip()
        return None

    # Extraction Logic
    # Extraction Logic
    # 1. Company Name
    data["Company Name"] = extract_value([r"Company Name:\s*(.*)", r"Client:\s*(.*)"], email_content)

    # 2. Date of Broadcast (Campaign Date / DOB)
    data["Date of Broadcast"] = extract_value([r"Campaign Date \(DOB\):\s*(.*)", r"Campaign Date:\s*(.*)", r"DOB:\s*(.*)"], email_content)

    # 3. Station Name - Handle multiple stations and filtering
    raw_stations = []
    station_patterns = [r"Station:\s*(.*)", r"Station Name:\s*(.*)"]
    for pattern in station_patterns:
        matches = re.findall(pattern, email_content, re.IGNORECASE | re.MULTILINE)
        raw_stations.extend(matches)
    
    # Flatten and split by comma if necessary, and clean up
    all_stations = []
    for raw in raw_stations:
        # Split by comma or semicolon
        parts = re.split(r'[;,]', raw)
        for part in parts:
            cleaned = part.strip()
            if cleaned:
                all_stations.append(cleaned)
    
    # Filter for Delhi stations
    delhi_stations = [s for s in all_stations if "delhi" in s.lower()]

    # 4. Main Timing details (Preferred Timing / Timing Instructions)
    data["Main Timing details"] = extract_value([r"Preferred Timing:\s*(.*)", r"Timing Instructions:\s*(.*)", r"Time:\s*(.*)"], email_content)

    # 5. Bonus Timing details
    data["Bonus Timing details"] = extract_value([r"Bonus:\s*(.*)", r"Bonus details:\s*(.*)"], email_content)

    # Handle missing fields (except Station Name which we handle separately)
    for key, value in data.items():
        if key != "Station Name" and value is None:
            data[key] = f"Please provide the missing detail: {key}"

    results = []
    
    if not delhi_stations:
        # If no Delhi stations found, we might want to return nothing or log it.
        # But if the user specifically asked for ONLY Delhi stations, we return empty list if none match.
        # However, if NO stations were found at all, maybe we should still output something? 
        # The user said "draft unhi stations ka bnega jo ki station ka bad delhi likha ho".
        # So if no Delhi, no draft.
        return []

    for station in delhi_stations:
        # Construct the Subject
        subject = f"Broadcast schedule of {data['Company Name']} on {station}"

        # Construct the Output Email Body
        body = f"""Broadcast schedule :-

DOB :- {data['Date of Broadcast']}  
Time :- {data['Main Timing details']}  
Bonus :- {data['Bonus Timing details']}  


Regards"""
        results.append((subject, body))

    return results

def process_pdf(file_path):
    """
    Extracts text from a PDF file and processes it as email content.
    Handles multiple instructions if they are separated by 'Company Name' or similar start markers.
    """
    try:
        text = ""
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n\n"
        
        if not text.strip():
            return []

        # Check for multiple campaigns/instructions
        # We look for the start of a new block, typically "Company Name:" or "Client:"
        # We'll use a regex to find the start indices
        start_pattern = r"(Company Name:|Client:)"
        matches = list(re.finditer(start_pattern, text, re.IGNORECASE))
        
        drafts = []
        
        if len(matches) > 1:
            # Split the text into chunks based on the start positions
            chunks = []
            for i in range(len(matches)):
                start = matches[i].start()
                end = matches[i+1].start() if i + 1 < len(matches) else len(text)
                chunks.append(text[start:end])
            
            for chunk in chunks:
                # Process each chunk as a separate email body
                chunk_drafts = process_email(chunk)
                if chunk_drafts:
                    drafts.extend(chunk_drafts)
        else:
            # Treat the whole text as one block
            drafts = process_email(text)
            
        return drafts

    except Exception as e:
        print(f"Error processing PDF {file_path}: {e}")
        return []

# Example Usage (Test with the provided input)
if __name__ == "__main__":
    sample_input = """
Company Name: Cipla Limited

Campaign Date (DOB): 14/11/2025

Station: FM Rainbow Delhi

Spot Duration: 1 × 60 sec

Category: Cat. II

Preferred Timing: After 1300 hrs (if possible)

Bonus: Bonus in Cat. II after 1300 hrs (if possible)

Net Payable Amount: ₹4634/-

Payment Status: Advance payment received on 13.11.2025

Extra Notes: Recording will be shared; contract attached
    """

    print("--- Input Email Content ---")
    print(sample_input.strip().encode('ascii', 'replace').decode())
    print("\n--- Generated Output Email ---")
    drafts = process_email(sample_input)
    if drafts:
        for i, (subject, body) in enumerate(drafts, 1):
            print(f"\n--- Draft {i} ---")
            print(f"Subject: {subject}")
            print(f"Body:\n{body}")
    else:
        print("No drafts created (no Delhi stations found).")
