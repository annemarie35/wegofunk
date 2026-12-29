#!/usr/bin/env python3
"""
Analyseur de données Wegofunk
Extrait et analyse le contenu des fichiers JSON d'export WordPress
"""

import json
import re
from collections import Counter, defaultdict
from datetime import datetime

def analyze_json_file(json_file_path):
    """Analyse un fichier JSON d'export Wegofunk"""
    print(f"\n🔍 Analyse de {json_file_path}")
    print("=" * 50)
    
    with open(json_file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # Navigation dans la structure
    rss_data = data['data']['rss']
    channel = rss_data['channel']
    
    print(f"📰 Titre: {channel['title']}")
    print(f"🌐 URL: {channel['link']}")
    print(f"📝 Description: {channel['description']}")
    print(f"🗓️ Date de publication: {channel['pubDate']}")
    print(f"🌍 Langue: {channel['language']}")
    
    # Analyser les catégories
    categories = []
    if isinstance(channel.get('{http://wordpress.org/export/1.0/}category'), list):
        categories = channel['{http://wordpress.org/export/1.0/}category']
    elif channel.get('{http://wordpress.org/export/1.0/}category'):
        categories = [channel['{http://wordpress.org/export/1.0/}category']]
    
    print(f"\n📂 Catégories ({len(categories)}):")
    for cat in categories:
        name = cat.get('{http://wordpress.org/export/1.0/}cat_name', 'Sans nom')
        nicename = cat.get('{http://wordpress.org/export/1.0/}category_nicename', '')
        print(f"  • {name} ({nicename})")
    
    # Analyser les articles
    items = channel.get('item', [])
    if not isinstance(items, list):
        items = [items] if items else []
    
    print(f"\n📄 Articles: {len(items)} trouvés")
    
    # Statistiques des articles
    post_types = Counter()
    post_status = Counter()
    authors = Counter()
    categories_used = Counter()
    years = Counter()
    
    articles_data = []
    
    for item in items:
        # Type de post
        post_type = item.get('{http://wordpress.org/export/1.0/}post_type', 'unknown')
        post_types[post_type] += 1
        
        # Status
        status = item.get('{http://wordpress.org/export/1.0/}status', 'unknown')
        post_status[status] += 1
        
        # Auteur
        author = item.get('{http://purl.org/dc/elements/1.1/}creator', 'Anonyme')
        authors[author] += 1
        
        # Date
        pub_date = item.get('pubDate', '')
        if pub_date:
            try:
                # Parser la date
                date_match = re.search(r'\d{4}', pub_date)
                if date_match:
                    years[date_match.group()] += 1
            except:
                pass
        
        # Catégories de l'article
        item_categories = item.get('category', [])
        if not isinstance(item_categories, list):
            item_categories = [item_categories] if item_categories else []
        
        for cat in item_categories:
            if isinstance(cat, dict):
                cat_name = cat.get('#text', cat.get('@attributes', {}).get('nicename', 'Sans catégorie'))
            else:
                cat_name = str(cat)
            categories_used[cat_name] += 1
        
        # Extraire les données de l'article
        article = {
            'title': item.get('title', 'Sans titre'),
            'link': item.get('link', ''),
            'pub_date': pub_date,
            'author': author,
            'post_type': post_type,
            'status': status,
            'categories': item_categories,
            'content': item.get('{http://purl.org/rss/1.0/modules/content/}encoded', ''),
            'excerpt': item.get('description', ''),
            'guid': item.get('guid', '')
        }
        articles_data.append(article)
    
    # Afficher les statistiques
    print(f"\n📊 Types de contenu:")
    for post_type, count in post_types.most_common():
        print(f"  • {post_type}: {count}")
    
    print(f"\n📈 Status des publications:")
    for status, count in post_status.most_common():
        print(f"  • {status}: {count}")
    
    print(f"\n✍️ Auteurs les plus actifs:")
    for author, count in authors.most_common(10):
        print(f"  • {author}: {count} articles")
    
    print(f"\n🗓️ Publications par année:")
    for year, count in sorted(years.items()):
        print(f"  • {year}: {count} articles")
    
    print(f"\n🏷️ Catégories les plus utilisées:")
    for category, count in categories_used.most_common(10):
        print(f"  • {category}: {count} articles")
    
    return articles_data, {
        'categories': categories,
        'post_types': post_types,
        'authors': authors,
        'years': years,
        'categories_used': categories_used
    }

def main():
    """Fonction principale"""
    json_files = [
        'backup_15-09-2010_15-09-2024.json',
        'backup_23-02-2011_23-02-2011.json',
        'backup_20-06-2012_20-06-2012.json'
    ]
    
    all_articles = []
    all_stats = defaultdict(Counter)
    
    for json_file in json_files:
        try:
            articles, stats = analyze_json_file(json_file)
            all_articles.extend(articles)
            
            # Fusionner les statistiques
            for key, counter in stats.items():
                all_stats[key].update(counter)
                
        except FileNotFoundError:
            print(f"❌ Fichier {json_file} non trouvé")
        except Exception as e:
            print(f"❌ Erreur avec {json_file}: {e}")
    
    print(f"\n🎯 RÉSUMÉ GLOBAL")
    print("=" * 50)
    print(f"📄 Total des articles: {len(all_articles)}")
    print(f"✍️ Nombre d'auteurs: {len(all_stats['authors'])}")
    print(f"🏷️ Catégories utilisées: {len(all_stats['categories_used'])}")
    print(f"📅 Période couverte: {min(all_stats['years'].keys()) if all_stats['years'] else 'N/A'} - {max(all_stats['years'].keys()) if all_stats['years'] else 'N/A'}")
    
    # Sauvegarder les données structurées
    output_file = 'wegofunk_articles_structured.json'
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump({
            'articles': all_articles,
            'statistics': {key: dict(counter) for key, counter in all_stats.items()},
            'extraction_date': datetime.now().isoformat()
        }, f, ensure_ascii=False, indent=2)
    
    print(f"\n💾 Données structurées sauvées dans: {output_file}")

if __name__ == "__main__":
    main()

