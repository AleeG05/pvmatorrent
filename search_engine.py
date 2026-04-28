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
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
        
        try:
            session = requests.Session()
            response = session.get(url, headers=headers, timeout=10)
            soup = BeautifulSoup(response.text, 'html.parser')

            # 1. ¿Hay magnets directos? (Nyaa, PirateBay, etc.)
            magnets_directos = soup.find_all('a', href=lambda x: x and x.startswith('magnet:'))

            if not magnets_directos:
                # 2. ESCANEO PROFUNDO (FitGirl y blogs)
                links_to_follow = []
                # Buscamos los títulos de los posts para entrar en ellos
                for entry in soup.find_all(['h1', 'h2'], class_=lambda x: x != 'site-title'):
                    a = entry.find('a', href=True)
                    if a and "fitgirl-repacks.site" in a['href']:
                        if a['href'] not in [l[0] for l in links_to_follow]:
                            links_to_follow.append((a['href'], a.get_text(strip=True)))

                for post_url, fallback_name in links_to_follow[:6]:
                    try:
                        res_post = session.get(post_url, headers=headers, timeout=5)
                        post_soup = BeautifulSoup(res_post.text, 'html.parser')
                        
                        # PRIORIDAD: Buscar el h1 del post para el nombre real
                        h1_title = post_soup.find('h1', class_='entry-title')
                        real_title = h1_title.get_text(strip=True) if h1_title else fallback_name
                        
                        # Buscar magnet dentro del post
                        magnet = post_soup.find('a', href=lambda x: x and x.startswith('magnet:'))
                        
                        if magnet:
                            # Buscar tamaño en el cuerpo del post
                            size_text = post_soup.get_text()
                            size_match = re.search(r'(Original Size:.*?(\d+[\.,]?\d*\s*(GB|MB)))', size_text, re.I)
                            size = size_match.group(2) if size_match else "N/A"
                            
                            results.append({
                                "name": f"[{config['site_name']}] {real_title}",
                                "size": size,
                                "seeds": "REPACK",
                                "magnet": magnet['href']
                            })
                    except: continue
            else:
                # 3. MODO DIRECTO (Trackers comunes)
                for m in magnets_directos:
                    parent = m.find_parent()
                    raw_name = m.get('title') or m.get_text(strip=True)
                    if len(raw_name) < 10:
                        # Si el link es solo un icono, buscamos el texto más descriptivo en la misma fila
                        grandparent = parent.find_parent() if parent else None
                        raw_name = parent.get_text(strip=True) if parent else "Magnet Link"
                    
                    clean_name = re.sub(r'\s+', ' ', raw_name).strip().split('\n')[0][:100]
                    size_match = re.search(r'(\d+[\.,]?\d*\s*(GB|MB|GiB|MiB))', parent.get_text() if parent else "", re.I)
                    
                    results.append({
                        "name": f"[{config['site_name']}] {clean_name}",
                        "size": size_match.group(1) if size_match else "N/A",
                        "seeds": "Direct",
                        "magnet": m['href']
                    })
        except: pass
        return results