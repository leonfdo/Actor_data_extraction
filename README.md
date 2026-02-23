# IMDb Actor Scraper

A Python script to scrape information about actors from their IMDb pages.

## Features

- Search for actors by name
- Extract actor information including:
  - Name
  - Birth information
  - Biography
  - Known for (top works)
  - Filmography
  - Profile image URL
- Save results to JSON file

## Installation

### Using uv (Recommended)

Install [uv](https://github.com/astral-sh/uv) if you haven't already:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Then install dependencies:

```bash
uv sync
```

Or run directly with uv:

```bash
uv run imdb_scraper.py "Tom Hanks"
```

### Using pip

```bash
pip install -r requirements.txt
```

## Usage

### Command Line

Using uv:

```bash
# Search by actor name
uv run imdb_scraper.py "Tom Hanks"

# Or use IMDb URL directly
uv run imdb_scraper.py "https://www.imdb.com/name/nm0000158/"

# Use --debug flag for troubleshooting
uv run imdb_scraper.py "Tom Hanks" --debug
```

Or with Python directly (after installing dependencies):

```bash
# Search by actor name
python imdb_scraper.py "Tom Hanks"

# Or use IMDb URL directly
python imdb_scraper.py "https://www.imdb.com/name/nm0000158/"
```

### As a Module

```python
from imdb_scraper import IMDBActorScraper

scraper = IMDBActorScraper()
actor_data = scraper.get_actor_info("Tom Hanks")
print(actor_data)
```

## Output

The script outputs actor information in JSON format to the console and saves it to a file named `{actor_name}_imdb.json`.

## Notes

- The script uses proper headers to mimic a browser request
- IMDb's HTML structure may change, which could require updates to the scraping logic
- Please be respectful of IMDb's robots.txt and rate limits
