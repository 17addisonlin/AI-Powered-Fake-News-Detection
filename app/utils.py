# Import necessary libraries for web scraping
import requests
from bs4 import BeautifulSoup

def extract_text_from_url(url: str) -> str:
    """
    Extract text from a news article provided by its URL.
    
    Args:
        url (str): URL of the news article to scrape.
    
    Returns:
        str: The extracted text from the article.
    """
    try:
        # Send an HTTP GET request to the URL
        response = requests.get(url)
        response.raise_for_status()  # Check if the request was successful (status code 200)
        
        # Parse the content of the page using BeautifulSoup
        soup = BeautifulSoup(response.text, "html.parser")
        
        # Extract all paragraph elements (<p>) from the HTML content
        paragraphs = soup.find_all('p')
        
        # Combine the text from all paragraphs into one string
        article_text = " ".join([para.get_text() for para in paragraphs])
        
        # Return the extracted text
        return article_text
    
    except requests.exceptions.RequestException as e:
        # Handle errors related to the HTTP request
        raise Exception(f"Error fetching the URL: {str(e)}")
    
    except Exception as e:
        # Handle any other errors
        raise Exception(f"Error extracting text from the URL: {str(e)}")
