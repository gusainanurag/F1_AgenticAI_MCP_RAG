import json
import time
import os
import requests
from bs4 import BeautifulSoup
from newspaper import Article

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
JSON_PATH = os.path.join(DATA_DIR, "all_content.json")

def get_article_urls(start_year):
    url_list = []
    page_number = ""
    while True:
        if page_number == "":
            url = f"https://www.racefans.net/category/race-reviews/{page_number}"
        else:
            url = f"https://www.racefans.net/category/race-reviews/page/{page_number}/"
        print(url)
        response = requests.get(url)
        soup = BeautifulSoup(response.text, "html.parser")
        page_number = int(list(soup.find('span', class_='current').stripped_strings)[-1])
        print(f"Scraping page {page_number}")

        articles = soup.find_all("article")
        for i in range(len(articles)):
            j = articles[i].find("a", class_="post-thumbnail-homepage")["href"]
            url_parts = j.split('/')
            year = url_parts[3]
            if int(year) < start_year:
                break
            url_list.append(j)
        if int(year) < start_year:
            print(f"year {start_year} reached, stopping scraping")
            break
        page_number += 1
    return url_list


def scrape_article(url):
    article = Article(url)
    article.download()
    article.parse()
    return {"title": article.title, "date": article.publish_date, "text": article.text, "url": url}


def get_all_content(url_list):
    print("Adding all content of urls to json file")
    os.makedirs(DATA_DIR, exist_ok=True)
    all_articles = []
    for i in url_list:
        try:
            d = scrape_article(i)
            if 'date' in d and hasattr(d['date'], 'strftime'):
                d['date'] = d['date'].strftime('%Y-%m-%d %H:%M:%S')
            all_articles.append(d)
            time.sleep(1)
            with open(JSON_PATH, "w") as json_file:
                json.dump(all_articles, json_file, indent=4)
        except Exception as e:
            print(f"Failed to scrape {i}: {e}")
    print(f"Done. Added {len(all_articles)} articles to json file with metadata")


if __name__ == "__main__":
    url_list = get_article_urls(2020)
    get_all_content(url_list)