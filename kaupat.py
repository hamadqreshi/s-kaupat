import csv
import json
import pandas as pd
import requests
import time

from bs4 import BeautifulSoup


api_url = 'https://api.s-kaupat.fi'

base_url = 'https://www.s-kaupat.fi'

image_url = 'https://cdn.s-cloud.fi/v1/w750_h750_q75/assets/dam-id/'

products_path = '/tuotteet/'

product_path = '/tuote/'


def get_json_data(url):
    headers = {
        'accept': '*/*',
        'accept-language': 'en-US,en;q=0.9',
        'content-type': 'application/json',
        'origin': base_url,
        'priority': 'u=1, i',
        'sec-ch-ua': '"Not A(Brand";v="8", "Chromium";v="132", "Google Chrome";v="132"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-platform': '"Windows"',
        'sec-fetch-dest': 'empty',
        'sec-fetch-mode': 'cors',
        'sec-fetch-site': 'same-site',
        'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/132.0.0.0 Safari/537.36',
        'x-client-name': 'skaupat-web',
        'x-client-version': 'production-fe9dadc01ec13946d571338f09ee5ecf3d258c2e',
    }

    json_list = []
    total_products = 1
    start=0

    slug = url.split(products_path)[-1]

    while start < total_products:
        params = {
            'operationName': 'RemoteFilteredProducts',
            'variables': json.dumps({
                "facets": [{"key": "brandName", "order": "asc"}, {"key": "labels"}],
                # "generatedSessionId": "fdd1919a-d462-4406-be3f-9ea9703d4217",
                "includeAgeLimitedByAlcohol": True,
                "limit": 100,
                "queryString": "",
                "searchProvider": "loop54",
                "slug": slug,
                "storeId": "513971200",
                "useRandomId": False,
                "from": start
            }),
            'extensions': '{"persistedQuery":{"version":1,"sha256Hash":"9dcfb3e7c603f878f4e5e2b73d3def72cc291ab414b0958b41f17ad6c2268119"}}',
        }

        response = requests.get(f'{api_url}/', params=params, headers=headers)
        
        data = response.json()

        total_products = data['data']['store']['products']['total']
        items = data['data']['store']['products']['items']
        json_list.append(items) 

        start += 100  

    return json_list if json_list else 0 


def get(url):
    response = requests.get(url)
    return BeautifulSoup(response.text, 'html.parser')


def soup_parse(container, writer):
    for item in container.select('article'):
        data = {}

        url_href = item.select_one('[data-test-id="product-card__productName"]').get('href')
        data['url'] = f"{base_url}{url_href}"

        data['name'] = item.select_one('[data-test-id="product-card__productName"]').get_text(strip=True)
        data['image_url'] = item.select_one('[data-test-id="product-card__productImage"] img').get('src')

        data['barcode'] = data['url'].split('/')[-1]

        print('Crawling URL: ' + data['url'])
        writer.writerow(data)
        

def json_parse(raw_json, writer):
    for list_ in raw_json:
        for item in list_:

            data = {}

            data['url'] = f"{base_url}{product_path}{item['slug']}/{item['ean']}"
            data['name'] = item['name']

            try:
                image_code = item['productDetails']['productImages']['mobileReadyHeroImage']['urlTemplate'] 
                
            except: 
                image_code = item['productDetails']['productImages']['mainImage']['urlTemplate']

            image_code = image_code.split('id/')[-1].split('.')[0]
            data['image_url'] = f"{image_url}{image_code}.jpg"

            data['barcode'] = item['ean']

            print('Crawling URL: ' + data['url'])
            writer.writerow(data)


def crawl_through_type(category, writer):
    category_link = f"{base_url}{products_path}{category['slug']}"
    soup = get(category_link)

    for carousel in soup.select('[data-test-id="section-products-container"]'):
        if not carousel.select_one('.show-more-link'):
            soup_parse(carousel, writer)
            

    for children in category['children']:
        show_more_link = f"{base_url}{products_path}{children['slug']}"

        raw_json = get_json_data(show_more_link)

        if raw_json:
            json_parse(raw_json, writer)


def crawler(writer):
    url = base_url
    soup = get(url)

    script_tag = soup.find("script", {"id": "__NEXT_DATA__"})
    raw_json = json.loads(script_tag.string.strip())

    for category_ in raw_json['props']['pageProps']['apolloState']:

        if 'link' in raw_json['props']['pageProps']['apolloState'][category_]:
            first_category_url = raw_json['props']['pageProps']['apolloState'][category_]['link']

            break

    soup = get(f'{base_url}{products_path}{first_category_url}')

    script_tag_ = soup.find("script", {"id": "__NEXT_DATA__"})
    raw_json_ = json.loads(script_tag_.string.strip())

    for category in raw_json_['props']['pageProps']['apolloState']['Store:{\"id\":\"513971200\"}']['navigation']:
        crawl_through_type(category, writer)
        

def main():
    start_time = time.time() 

    with open('products.csv', 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=[
            'url',
            'barcode',
            'name',
            'image_url',
        ])
        writer.writeheader()
        crawler(writer)

    df = pd.read_csv('products.csv')  
    df = df.drop_duplicates(subset=['url'], keep='first')  
    df.to_csv('products.csv', index=False, encoding='utf-8')

    end_time = time.time()

    elapsed_time = end_time - start_time

    minutes = int(elapsed_time // 60)
    seconds = int(elapsed_time % 60)

    print(f"It took {minutes} minutes and {seconds} seconds to run the script.")


if __name__ == '__main__':
    main()