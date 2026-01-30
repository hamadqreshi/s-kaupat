import requests
import csv
from bs4 import BeautifulSoup
import pandas as pd

import json


def get_end_data(url, start, json_list):
    # print(url)
    headers = {
        'accept': '*/*',
        'accept-language': 'en-US,en;q=0.9',
        'content-type': 'application/json',
        'origin': 'https://www.s-kaupat.fi',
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

    params = {
        'operationName': 'RemoteFilteredProducts',
        'variables': json.dumps({
            "facets": [{"key": "brandName", "order": "asc"}, {"key": "labels"}],
            "generatedSessionId": "fdd1919a-d462-4406-be3f-9ea9703d4217",
            "includeAgeLimitedByAlcohol": True,
            "limit": 100,
            "queryString": "",
            "searchProvider": "loop54",
            "slug": url.split('/tuotteet/')[-1],  # Ensure `url` is a string
            "storeId": "513971200",
            "useRandomId": False,
            "from": 0  # Integer is now safely included in JSON
        }),
        'extensions': '{"persistedQuery":{"version":1,"sha256Hash":"9dcfb3e7c603f878f4e5e2b73d3def72cc291ab414b0958b41f17ad6c2268119"}}',
    }

    response = requests.get('https://api.s-kaupat.fi/', params=params, headers=headers).json()
    # print(response['data']['store']['products']['total'])

    if response['data']['store']['products']['total'] > start+100:
        items = response['data']['store']['products']['items']
        json_list.append(items)

        get_end_data(url, start+100, json_list)
        return json_list
        
    
    elif response['data']['store']['products']['total'] ==  0:
        return 0
    
    else:
        items = response['data']['store']['products']['items']
        json_list.append(items)
        return json_list


def get(url):
    response = requests.get(url)
    return BeautifulSoup(response.text, 'html.parser')


def soup_parse(container, writer):
    for item in container.select('.sc-56917d82-1'):
        data = {}

        data['url'] = item.select_one('[data-test-id="product-card__productName"]').get('href')
        data['name'] = item.select_one('[data-test-id="product-card__productName"]').get_text(strip=True)
        data['image_url'] = item.select_one('[data-test-id="product-card__productImage"]').get('src')

        data['EAN'] = data['url'].split('/')[-1]
        data['status'] = '1'

        print(data)
        writer.writerow(data)
    

def json_parse(raw_json, writer):
    for list_ in raw_json:
        for item in list_:

            data = {}

            data['url'] = f"https://www.s-kaupat.fi/tuote/{item['slug']}/{item['ean']}"
            data['name'] = item['name']

            try:
                image_code = item['productDetails']['productImages']['mobileReadyHeroImage']['urlTemplate'] 
                
            except: 
                image_code = item['productDetails']['productImages']['mainImage']['urlTemplate']

            image_code = image_code.split('id/')[-1].split('.')[0]
            data['image_url'] = f"https://cdn.s-cloud.fi/v1/w750_h750_q75/assets/dam-id/{image_code}.jpg"

            data['EAN'] = item['ean']

            print(data)
            writer.writerow(data)
        

def crawler(writer):
    url = 'https://www.s-kaupat.fi/tuotteet/hedelmat-ja-vihannekset-1'
    soup = get(url)

    temp = 0
    script_tag = soup.find("script", {"id": "__NEXT_DATA__"})
    raw_json = json.loads(script_tag.string.strip())

    for i in raw_json['props']['pageProps']['apolloState']:

        if 'link' in raw_json['props']['pageProps']['apolloState'][i]:
            url = raw_json['props']['pageProps']['apolloState'][i]['link']

            if url == '/tuotteet/uutuustuotteet':
                temp = 1
            
            if temp:
                sub_url = 'https://www.s-kaupat.fi' + url

                soup = get(sub_url)

                for container in soup.select('[data-test-id="section-products-container"]'):
                    if container.select_one('.show-more-link'):
                        
                        json_list = []
                        sub_category_url = container.select_one('.show-more-link').get('href')

                        end_data_json = get_end_data(sub_category_url, 0, json_list)

                        if end_data_json:
                            json_parse(end_data_json, writer)

                        else:
                            print('yes')
                            writer.writerow({'sub_category_url': sub_category_url, 'sub_url': sub_url, 'category_url': url, 'status': '0'})
                    
                    else:
                        soup_parse(container, writer)

def main():
    with open('data.csv', 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=[
            'sub_url',
            'sub_category_url',
            'category_url',
            'url',
            'EAN',
            'name',
            'image_url',
            'status'
        ])
        writer.writeheader()
        crawler(writer)

        df = pd.read_csv('data.csv')  # Read CSV into DataFrame
        df = df.drop_duplicates(keep='first')  # Drop duplicates based on all columns
        df.to_csv('cleaned.csv', index=False, encoding='utf-8')


# main()
import hashlib

build_id = "1a23a243"
sha256_result = hashlib.sha256(build_id.encode()).hexdigest()
print(sha256_result)