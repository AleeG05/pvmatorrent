import os, json, requests, re
from bs4 import BeautifulSoup

class SearchEngine:
    def __init__(self, sources_dir="sources"):
        self.sources_dir = sources_dir
        if not os.path.exists(self.sources_dir): os.makedirs(self.sources_dir)

    def search_all(self, query):
        all_results = []
        for filename in os.listdir(self.sources_dir):
            if filename.endswith(".json"):
                try:
                    with open(os.path.join(self.sources_dir, filename), 'r', encoding='utf-8') as f:
                        config = json.load(f)
                        all_results.extend(self.smart_scraper(query, config))
                except: continue
        return all_results

    def smart_scraper(self, query, config):
        results = []
        url = config['search_url'].replace("{query}", query)
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/110.0.0.0'}
        
        try:
            session = requests.Session()
            response = session.get(url, headers=headers, timeout=10)
            soup = BeautifulSoup(response.text, 'html.parser')

            magnets = soup.find_all('a', href=lambda x: x and x.startswith('magnet:'))

            if not magnets:
                links_to_follow = []
                for entry in soup.find_all(['h1', 'h2', 'article']):
                    a = entry.find('a', href=True)
                    if a and a['href'].startswith('http'):
                        if a['href'] not in [l[0] for l in links_to_follow]:
                            links_to_follow.append((a['href'], a.get_text(strip=True)))

                for post_url, fallback_name in links_to_follow[:8]:
                    try:
                        res_p = session.get(post_url, headers=headers, timeout=5)
                        s_p = BeautifulSoup(res_p.text, 'html.parser')
                        h1 = s_p.find('h1')
                        real_name = h1.get_text(strip=True) if h1 else fallback_name
                        m_inner = s_p.find('a', href=lambda x: x and x.startswith('magnet:'))
                        if m_inner:
                            size_m = re.search(r'(\d+[\.,]?\d*\s*(GB|MB|GiB|MiB))', s_p.get_text(), re.I)
                            results.append({
                                "name": f"[{config['site_name']}] {real_name}",
                                "size": size_m.group(1) if size_m else "N/A",
                                "seeds": "OK",
                                "magnet": m_inner['href']
                            })
                    except: continue
            else:
                for m in magnets:
                    parent = m.find_parent()
                    raw_n = m.get('title') or parent.get_text(strip=True)
                    clean_n = re.sub(r'\s+', ' ', raw_n).strip().split('\n')[0][:100]
                    size_m = re.search(r'(\d+[\.,]?\d*\s*(GB|MB|GiB|MiB))', parent.get_text(), re.I)
                    results.append({
                        "name": f"[{config['site_name']}] {clean_n}",
                        "size": size_m.group(1) if size_m else "N/A",
                        "seeds": "Direct",
                        "magnet": m['href']
                    })
        except: pass
        return results