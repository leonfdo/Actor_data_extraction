#!/usr/bin/env python3
"""
IMDb Actor Scraper
Scrapes information about a specific actor from their IMDb page.
"""

import requests
from bs4 import BeautifulSoup
import json
import sys
import re
from urllib.parse import quote, urljoin


class IMDBActorScraper:
    """Scraper for IMDb actor pages."""
    
    BASE_URL = "https://www.imdb.com"
    HEADERS = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.5',
        'Accept-Encoding': 'gzip, deflate',
        'Connection': 'keep-alive',
    }
    
    def __init__(self, debug=False):
        self.session = requests.Session()
        self.session.headers.update(self.HEADERS)
        self.debug = debug
    
    def search_actor(self, actor_name):
        """Search for an actor by name and return the first result URL."""
        search_url = f"{self.BASE_URL}/find/?q={quote(actor_name)}&s=nm&ref_=fn_nm"
        
        try:
            response = self.session.get(search_url, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Try multiple selector strategies for search results
            result = (soup.find('td', class_='result_text') or
                     soup.find('div', class_='ipc-metadata-list-summary-item') or
                     soup.find('li', class_='ipc-metadata-list-summary-item') or
                     soup.select_one('a[href*="/name/nm"]'))
            
            if result:
                link = result.find('a') if hasattr(result, 'find') else result
                if link and link.get('href'):
                    href = link.get('href')
                    if href.startswith('/name/nm'):
                        return urljoin(self.BASE_URL, href)
            
            # Alternative: look for any link with /name/nm pattern
            all_links = soup.find_all('a', href=re.compile(r'/name/nm\d+'))
            if all_links:
                return urljoin(self.BASE_URL, all_links[0]['href'])
            
            return None
        except Exception as e:
            print(f"Error searching for actor: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def scrape_actor_page(self, url):
        """Scrape information from an actor's IMDb page."""
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            if self.debug:
                print(f"Response status: {response.status_code}")
                print(f"Response URL: {response.url}")
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            actor_data = {}
            
            # Extract name - try multiple selectors
            name_elem = (soup.find('h1', class_='header') or 
                        soup.find('h1', {'data-testid': 'hero-title-block__title'}) or
                        soup.find('span', class_='hero__primary-text') or
                        soup.select_one('h1[data-testid="hero-title-block__title"]') or
                        soup.find('h1'))
            if name_elem:
                actor_data['name'] = name_elem.get_text(strip=True)
            
            # Extract birth info - try multiple selectors
            birth_info = (soup.find('div', id='name-born-info') or
                         soup.find('div', {'data-testid': 'birth-and-death-birthdate'}) or
                         soup.find('div', class_='ipc-metadata-list-item__content-container'))
            if birth_info:
                birth_text = birth_info.get_text(strip=True)
                actor_data['birth_info'] = birth_text
                
                # Try to extract birth date
                birth_date_match = re.search(r'Born[:\s]+([^\(\)]+)', birth_text, re.IGNORECASE)
                if birth_date_match:
                    actor_data['birth_date'] = birth_date_match.group(1).strip()
            
            # Extract known for (top works) - updated selectors
            known_for = []
            # Try multiple selector strategies
            known_for_section = (soup.find('div', id='knownfor') or
                               soup.find('section', {'data-testid': 'known-for'}) or
                               soup.find('div', class_='knownfor') or
                               soup.select_one('[data-testid="known-for"]'))
            
            if known_for_section:
                # Try different item selectors
                items = known_for_section.find_all('div', class_='knownfor-title')
                if not items:
                    items = known_for_section.find_all('div', class_='ipc-metadata-list-summary-item')
                if not items:
                    items = known_for_section.select('div[class*="knownfor"]')
                if not items:
                    items = known_for_section.find_all('li', class_='ipc-metadata-list-summary-item')
                
                for item in items:
                    # Try multiple ways to find title
                    title_link = (item.find('a', href=re.compile(r'/title/')) or
                                 item.find('a', class_=re.compile(r'title')) or
                                 item.select_one('a[href*="/title/"]'))
                    
                    if title_link:
                        title = title_link.get_text(strip=True)
                        if title:
                            # Try to find role
                            role_elem = (item.find('span', class_='knownfor-ellipsis') or
                                       item.find('div', class_='ipc-metadata-list-summary-item__li') or
                                       item.find('span', class_='ipc-metadata-list-summary-item__li'))
                            
                            known_for.append({
                                'title': title,
                                'url': urljoin(self.BASE_URL, title_link.get('href', '')),
                                'role': role_elem.get_text(strip=True) if role_elem else None
                            })
            
            actor_data['known_for'] = known_for
            
            # Extract filmography - updated selectors
            filmography = []
            filmography_section = (soup.find('div', id='filmography') or
                                 soup.find('section', {'data-testid': 'filmography'}) or
                                 soup.find('div', class_='filmo-category-section'))
            
            if filmography_section:
                # Try different credit selectors
                credits = filmography_section.find_all('div', class_='filmo-row')
                if not credits:
                    credits = filmography_section.find_all('div', class_='ipc-metadata-list-summary-item')
                if not credits:
                    credits = filmography_section.find_all('li', class_='ipc-metadata-list-summary-item')
                if not credits:
                    credits = filmography_section.select('div[class*="filmo"]')
                
                for credit in credits[:20]:  # Limit to first 20
                    # Try multiple ways to find title
                    title_link = None
                    b_tag = credit.find('b')
                    if b_tag:
                        title_link = b_tag.find('a')
                    if not title_link:
                        title_link = (credit.find('a', href=re.compile(r'/title/')) or
                                     credit.select_one('a[href*="/title/"]'))
                    
                    if title_link and title_link.get('href'):
                        title = title_link.get_text(strip=True)
                        
                        if title:
                            # Find year
                            year_elem = (credit.find('span', class_='year_column') or
                                       credit.find('span', class_='ipc-metadata-list-summary-item__li') or
                                       credit.find('span', string=re.compile(r'\d{4}')))
                            
                            # Find role
                            role_elem = (credit.find('a', href=re.compile(r'/character/')) or
                                       credit.find('a', href=re.compile(r'/name/')))
                            
                            filmography.append({
                                'title': title,
                                'url': urljoin(self.BASE_URL, title_link.get('href', '')),
                                'year': year_elem.get_text(strip=True) if year_elem else None,
                                'role': role_elem.get_text(strip=True) if role_elem else None
                            })
            
            # If still no filmography, try alternative approach
            if not filmography:
                # Look for filmography section or any section with title links
                filmography_sections = soup.find_all(string=re.compile(r'filmography|actor|actress', re.IGNORECASE))
                for section_text in filmography_sections:
                    parent = section_text.parent if hasattr(section_text, 'parent') else None
                    if parent:
                        # Find title links in this section
                        title_links = parent.find_all_next('a', href=re.compile(r'/title/tt'), limit=20)
                        for link in title_links:
                            title = link.get_text(strip=True)
                            if title and title not in [item['title'] for item in filmography]:
                                # Try to find year nearby
                                year_elem = None
                                next_sibling = link.find_next_sibling()
                                if next_sibling:
                                    year_match = re.search(r'\b(19|20)\d{2}\b', next_sibling.get_text() if hasattr(next_sibling, 'get_text') else str(next_sibling))
                                    if year_match:
                                        year_elem = year_match.group(0)
                                
                                filmography.append({
                                    'title': title,
                                    'url': urljoin(self.BASE_URL, link.get('href', '')),
                                    'year': year_elem,
                                    'role': None
                                })
                            if len(filmography) >= 20:
                                break
                        if filmography:
                            break
            
            actor_data['filmography'] = filmography
            
            # Extract profile image - try multiple selectors
            image_elem = (soup.find('img', id='name-poster') or
                         soup.find('img', class_='ipc-image') or
                         soup.select_one('img[data-testid="hero-image"]') or
                         soup.find('img', src=re.compile(r'imdb-api.com|media-amazon')))
            if image_elem:
                actor_data['image_url'] = image_elem.get('src', '') or image_elem.get('data-src', '')
            
            # Extract biography/mini bio - try multiple selectors
            bio_elem = (soup.find('div', class_='name-trivia-bio-text') or
                       soup.find('div', class_='ipc-html-content-inner-div') or
                       soup.find('div', {'data-testid': 'biography'}) or
                       soup.select_one('[data-testid="biography"]'))
            
            if bio_elem:
                bio_div = (bio_elem.find('div', class_='inline') or
                          bio_elem.find('div', class_='ipc-html-content-inner-div') or
                          bio_elem)
                if bio_div:
                    bio_text = bio_div.get_text(strip=True)
                    if bio_text:
                        actor_data['biography'] = bio_text
                        actor_data['mini_bio'] = bio_text[:500]  # First 500 chars as mini bio
            
            # Additional: Try to get metadata from JSON-LD or script tags
            script_tags = soup.find_all('script', type='application/ld+json')
            for script in script_tags:
                try:
                    data = json.loads(script.string)
                    if isinstance(data, dict) and data.get('@type') == 'Person':
                        if 'name' in data and 'name' not in actor_data:
                            actor_data['name'] = data['name']
                        if 'birthDate' in data and 'birth_date' not in actor_data:
                            actor_data['birth_date'] = data['birthDate']
                        if 'image' in data and 'image_url' not in actor_data:
                            actor_data['image_url'] = data['image']
                except:
                    pass
            
            # Try to extract from embedded JSON data in script tags
            all_scripts = soup.find_all('script')
            for script in all_scripts:
                if script.string and ('knownFor' in script.string or 'filmography' in script.string.lower()):
                    try:
                        # Look for JSON objects in the script
                        json_matches = re.findall(r'\{[^{}]*"knownFor"[^{}]*\}', script.string)
                        for match in json_matches:
                            try:
                                data = json.loads(match)
                                if 'knownFor' in data and isinstance(data['knownFor'], list):
                                    for item in data['knownFor']:
                                        if isinstance(item, dict) and 'name' in item:
                                            known_for.append({
                                                'title': item.get('name', ''),
                                                'url': urljoin(self.BASE_URL, item.get('url', '')),
                                                'role': item.get('character', None)
                                            })
                            except:
                                pass
                    except:
                        pass
            
            # If still no known_for, try looking for links with specific patterns
            if not known_for:
                # Look for "Known for" section header and nearby links
                known_for_headers = soup.find_all(string=re.compile(r'known for', re.IGNORECASE))
                for header in known_for_headers:
                    # NavigableString has a parent attribute
                    parent = header.parent if hasattr(header, 'parent') else None
                    
                    if parent:
                        # Find all title links near this header
                        title_links = parent.find_all_next('a', href=re.compile(r'/title/tt'), limit=6)
                        for link in title_links:
                            title = link.get_text(strip=True)
                            if title and title not in [item['title'] for item in known_for]:
                                known_for.append({
                                    'title': title,
                                    'url': urljoin(self.BASE_URL, link.get('href', '')),
                                    'role': None
                                })
                        break
                
                # Alternative: Just find all title links on the page and take first few
                if not known_for:
                    all_title_links = soup.find_all('a', href=re.compile(r'/title/tt\d+'), limit=10)
                    for link in all_title_links:
                        title = link.get_text(strip=True)
                        if title and len(title) > 0 and title not in [item['title'] for item in known_for]:
                            known_for.append({
                                'title': title,
                                'url': urljoin(self.BASE_URL, link.get('href', '')),
                                'role': None
                            })
                        if len(known_for) >= 6:
                            break
            
            actor_data['known_for'] = known_for
            
            if self.debug:
                print(f"Extracted data keys: {list(actor_data.keys())}")
                print(f"Found {len(actor_data.get('known_for', []))} known for items")
                print(f"Found {len(actor_data.get('filmography', []))} filmography items")
            
            return actor_data
            
        except requests.RequestException as e:
            print(f"Error fetching page: {e}")
            return None
        except Exception as e:
            print(f"Error parsing page: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def get_actor_info(self, actor_input):
        """
        Get actor information from IMDb.
        
        Args:
            actor_input: Either an actor name or IMDb URL
            
        Returns:
            Dictionary containing actor information
        """
        # Check if input is a URL
        if actor_input.startswith('http'):
            url = actor_input
        else:
            # Search for the actor
            print(f"Searching for '{actor_input}'...")
            url = self.search_actor(actor_input)
            if not url:
                print(f"Could not find actor: {actor_input}")
                return None
            print(f"Found actor page: {url}")
        
        # Scrape the actor page
        print("Scraping actor information...")
        return self.scrape_actor_page(url)


def main():
    """Main function to run the scraper."""
    if len(sys.argv) < 2:
        print("Usage: python imdb_scraper.py <actor_name_or_url> [--debug]")
        print("\nExamples:")
        print("  python imdb_scraper.py 'Tom Hanks'")
        print("  python imdb_scraper.py 'https://www.imdb.com/name/nm0000158/'")
        print("  python imdb_scraper.py 'Tom Hanks' --debug")
        sys.exit(1)
    
    args = sys.argv[1:]
    debug = '--debug' in args
    if debug:
        args.remove('--debug')
    
    actor_input = ' '.join(args)
    
    scraper = IMDBActorScraper(debug=debug)
    actor_data = scraper.get_actor_info(actor_input)
    
    if actor_data:
        print("\n" + "="*60)
        print("ACTOR INFORMATION")
        print("="*60)
        print(json.dumps(actor_data, indent=2, ensure_ascii=False))
        
        # Also save to file
        output_file = f"{actor_data.get('name', 'actor').replace(' ', '_').lower()}_imdb.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(actor_data, f, indent=2, ensure_ascii=False)
        print(f"\nData saved to: {output_file}")
    else:
        print("Failed to retrieve actor information.")
        sys.exit(1)


if __name__ == "__main__":
    main()
