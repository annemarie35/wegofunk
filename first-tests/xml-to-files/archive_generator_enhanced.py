#!/usr/bin/env python3
"""
Générateur d'archive HTML amélioré pour Wegofunk
Crée une archive consultable avec lecture complète des articles
"""

import json
import os
import re
from datetime import datetime
from collections import defaultdict
import html as html_module

def clean_html(text):
    """Nettoie le HTML et extrait le texte"""
    if not text:
        return ""
    
    # Préserver certaines balises importantes
    text = str(text)
    # Convertir les paragraphes en sauts de ligne
    text = re.sub(r'<p[^>]*>', '\n', text)
    text = re.sub(r'</p>', '\n', text)
    text = re.sub(r'<br[^>]*/?>', '\n', text)
    
    # Préserver les liens
    text = re.sub(r'<a[^>]*href=["\']([^"\']*)["\'][^>]*>([^<]*)</a>', r'[\2](\1)', text)
    
    # Supprimer les autres balises HTML
    text = re.sub(r'<[^>]+>', '', text)
    # Décoder les entités HTML
    text = html_module.unescape(text)
    # Nettoyer les espaces multiples
    text = re.sub(r'\n\s*\n', '\n\n', text)
    text = re.sub(r' +', ' ', text)
    text = text.strip()
    
    return text

def clean_html_excerpt(text, max_length=500):
    """Version pour les extraits courts"""
    cleaned = clean_html(text)
    if len(cleaned) > max_length:
        return cleaned[:max_length] + "..."
    return cleaned

def extract_year_from_date(date_str):
    """Extrait l'année d'une date"""
    if not date_str:
        return "Non daté"
    
    match = re.search(r'\b(20\d{2})\b', str(date_str))
    return match.group(1) if match else "Non daté"

def generate_archive_html(json_files):
    """Génère l'archive HTML complète avec lecture d'articles"""
    
    print("🚀 Génération de l'archive Wegofunk améliorée...")
    
    # Collecter tous les articles
    all_articles = []
    
    for json_file in json_files:
        if not os.path.exists(json_file):
            print(f"⚠️ Fichier {json_file} introuvable")
            continue
            
        print(f"📖 Lecture de {json_file}")
        
        with open(json_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Extraire les articles
        channel = data['data']['rss']['channel']
        items = channel.get('item', [])
        
        if not isinstance(items, list):
            items = [items] if items else []
        
        for item in items:
            # Extraire les catégories
            categories = []
            item_categories = item.get('category', [])
            if not isinstance(item_categories, list):
                item_categories = [item_categories] if item_categories else []
            
            for cat in item_categories:
                if isinstance(cat, dict):
                    if '#text' in cat:
                        categories.append(cat['#text'])
                    elif '@attributes' in cat and 'nicename' in cat['@attributes']:
                        categories.append(cat['@attributes']['nicename'])
                elif isinstance(cat, str):
                    categories.append(cat)
            
            # Extraire le contenu complet
            full_content = item.get('{http://purl.org/rss/1.0/modules/content/}encoded', '')
            excerpt_content = item.get('description', '')
            
            article = {
                'title': clean_html(item.get('title', 'Sans titre')),
                'link': item.get('link', ''),
                'pub_date': item.get('pubDate', ''),
                'year': extract_year_from_date(item.get('pubDate', '')),
                'author': item.get('{http://purl.org/dc/elements/1.1/}creator', 'Anonyme'),
                'content_full': clean_html(full_content),
                'content_excerpt': clean_html_excerpt(excerpt_content or full_content),
                'categories': categories,
                'post_type': item.get('{http://wordpress.org/export/1.0/}post_type', 'article'),
                'status': item.get('{http://wordpress.org/export/1.0/}status', 'publish'),
                'guid': item.get('guid', '')
            }
            
            # Ne garder que les articles publiés avec du contenu
            if (article['status'] == 'publish' and 
                article['title'] != 'Sans titre' and 
                (article['content_full'] or article['content_excerpt'])):
                all_articles.append(article)
    
    # Trier par date (plus récent en premier)
    all_articles.sort(key=lambda x: x['pub_date'], reverse=True)
    
    print(f"📄 {len(all_articles)} articles à archiver")
    
    # Organiser par catégories et années
    by_category = defaultdict(list)
    by_year = defaultdict(list)
    
    for article in all_articles:
        by_year[article['year']].append(article)
        for cat in article['categories']:
            by_category[cat].append(article)
    
    # Générer le HTML
    html_content = generate_html_template(all_articles, by_category, by_year)
    
    # Sauvegarder
    output_file = 'wegofunk_archive_enhanced.html'
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    print(f"✅ Archive améliorée générée : {output_file}")
    return output_file

def generate_html_template(articles, by_category, by_year):
    """Génère le template HTML complet avec modal de lecture"""
    
    # Statistiques
    total_articles = len(articles)
    total_categories = len(by_category)
    years = sorted(by_year.keys(), reverse=True)
    top_categories = sorted(by_category.items(), key=lambda x: len(x[1]), reverse=True)[:10]
    
    html = f"""<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Archives Wegofunk - Magazine Funk, Soul, Jazz & Latin</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: 'Georgia', serif;
            line-height: 1.6;
            color: #2c1810;
            background: linear-gradient(135deg, #f4f1e8 0%, #e8dcc0 100%);
            min-height: 100vh;
        }}
        
        .header {{
            background: linear-gradient(135deg, #8b4513 0%, #d2691e 100%);
            color: white;
            text-align: center;
            padding: 2rem 1rem;
            box-shadow: 0 4px 15px rgba(139, 69, 19, 0.3);
        }}
        
        .header h1 {{
            font-size: 2.5rem;
            margin-bottom: 0.5rem;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }}
        
        .header p {{
            font-size: 1.1rem;
            opacity: 0.9;
        }}
        
        .stats {{
            background: rgba(255,255,255,0.9);
            margin: 2rem auto;
            max-width: 1200px;
            padding: 1.5rem;
            border-radius: 10px;
            box-shadow: 0 4px 15px rgba(0,0,0,0.1);
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 1rem;
            text-align: center;
        }}
        
        .stat-item {{
            padding: 1rem;
            border-left: 4px solid #d2691e;
        }}
        
        .stat-number {{
            font-size: 2rem;
            font-weight: bold;
            color: #8b4513;
        }}
        
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            padding: 2rem 1rem;
        }}
        
        .search-box {{
            background: white;
            padding: 1.5rem;
            border-radius: 10px;
            margin-bottom: 2rem;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }}
        
        .search-input {{
            width: 100%;
            padding: 0.8rem;
            font-size: 1rem;
            border: 2px solid #d2691e;
            border-radius: 5px;
            outline: none;
        }}
        
        .search-input:focus {{
            border-color: #8b4513;
            box-shadow: 0 0 5px rgba(139, 69, 19, 0.3);
        }}
        
        .filters {{
            display: flex;
            gap: 1rem;
            margin-bottom: 2rem;
            flex-wrap: wrap;
        }}
        
        .filter-btn {{
            background: #8b4513;
            color: white;
            border: none;
            padding: 0.5rem 1rem;
            border-radius: 20px;
            cursor: pointer;
            transition: all 0.3s ease;
        }}
        
        .filter-btn:hover, .filter-btn.active {{
            background: #d2691e;
            transform: translateY(-2px);
        }}
        
        .articles-grid {{
            display: grid;
            gap: 1.5rem;
            grid-template-columns: repeat(auto-fit, minmax(350px, 1fr));
        }}
        
        .article-card {{
            background: white;
            border-radius: 10px;
            padding: 1.5rem;
            box-shadow: 0 4px 15px rgba(0,0,0,0.1);
            transition: transform 0.3s ease, box-shadow 0.3s ease;
            border-left: 5px solid #d2691e;
        }}
        
        .article-card:hover {{
            transform: translateY(-5px);
            box-shadow: 0 8px 25px rgba(0,0,0,0.15);
        }}
        
        .article-title {{
            font-size: 1.3rem;
            color: #8b4513;
            margin-bottom: 0.5rem;
            font-weight: bold;
            cursor: pointer;
            transition: color 0.3s ease;
        }}
        
        .article-title:hover {{
            color: #d2691e;
            text-decoration: underline;
        }}
        
        .read-more-btn {{
            background: #8b4513;
            color: white;
            border: none;
            padding: 0.5rem 1rem;
            border-radius: 5px;
            cursor: pointer;
            font-size: 0.9rem;
            margin-top: 1rem;
            transition: background 0.3s ease;
        }}
        
        .read-more-btn:hover {{
            background: #d2691e;
        }}
        
        .article-meta {{
            color: #666;
            font-size: 0.9rem;
            margin-bottom: 1rem;
        }}
        
        .article-excerpt {{
            color: #444;
            margin-bottom: 1rem;
            line-height: 1.5;
        }}
        
        .article-categories {{
            display: flex;
            flex-wrap: wrap;
            gap: 0.5rem;
        }}
        
        .category-tag {{
            background: #f0e6d2;
            color: #8b4513;
            padding: 0.3rem 0.8rem;
            border-radius: 15px;
            font-size: 0.8rem;
            border: 1px solid #d2691e;
        }}
        
        /* Modal pour lecture complète */
        .modal {{
            display: none;
            position: fixed;
            z-index: 1000;
            left: 0;
            top: 0;
            width: 100%;
            height: 100%;
            background-color: rgba(0,0,0,0.8);
            animation: fadeIn 0.3s ease;
        }}
        
        .modal-content {{
            background-color: #fefefe;
            margin: 2% auto;
            padding: 0;
            border-radius: 10px;
            width: 90%;
            max-width: 800px;
            max-height: 90vh;
            overflow-y: auto;
            position: relative;
            animation: slideIn 0.3s ease;
        }}
        
        .modal-header {{
            background: linear-gradient(135deg, #8b4513 0%, #d2691e 100%);
            color: white;
            padding: 1.5rem;
            border-radius: 10px 10px 0 0;
            position: sticky;
            top: 0;
            z-index: 1001;
        }}
        
        .modal-title {{
            font-size: 1.5rem;
            margin-bottom: 0.5rem;
        }}
        
        .modal-meta {{
            opacity: 0.9;
            font-size: 0.9rem;
        }}
        
        .modal-body {{
            padding: 2rem;
            line-height: 1.8;
            font-size: 1.1rem;
        }}
        
        .modal-body p {{
            margin-bottom: 1rem;
        }}
        
        .close {{
            color: white;
            float: right;
            font-size: 2rem;
            font-weight: bold;
            cursor: pointer;
            line-height: 1;
        }}
        
        .close:hover {{
            opacity: 0.7;
        }}
        
        .footer {{
            background: #8b4513;
            color: white;
            text-align: center;
            padding: 2rem;
            margin-top: 3rem;
        }}
        
        @keyframes fadeIn {{
            from {{ opacity: 0; }}
            to {{ opacity: 1; }}
        }}
        
        @keyframes slideIn {{
            from {{ 
                opacity: 0;
                transform: translateY(-50px);
            }}
            to {{ 
                opacity: 1;
                transform: translateY(0);
            }}
        }}
        
        @media (max-width: 768px) {{
            .header h1 {{
                font-size: 2rem;
            }}
            
            .articles-grid {{
                grid-template-columns: 1fr;
            }}
            
            .filters {{
                justify-content: center;
            }}
            
            .modal-content {{
                width: 95%;
                margin: 5% auto;
            }}
            
            .modal-body {{
                padding: 1rem;
                font-size: 1rem;
            }}
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>🎵 Archives Wegofunk</h1>
        <p>Magazine Funk, Soul, Jazz, Latin & Afrogrooves • 2006-2012</p>
        <p><small>✨ Cliquez sur un titre pour lire l'article complet</small></p>
    </div>
    
    <div class="stats">
        <div class="stat-item">
            <div class="stat-number">{total_articles}</div>
            <div>Articles</div>
        </div>
        <div class="stat-item">
            <div class="stat-number">{total_categories}</div>
            <div>Catégories</div>
        </div>
        <div class="stat-item">
            <div class="stat-number">{len(years)}</div>
            <div>Années</div>
        </div>
        <div class="stat-item">
            <div class="stat-number">2006-2012</div>
            <div>Période</div>
        </div>
    </div>
    
    <div class="container">
        <div class="search-box">
            <input type="text" class="search-input" placeholder="🔍 Rechercher dans les archives (titre, contenu, auteur...)">
        </div>
        
        <div class="filters">
            <button class="filter-btn active" data-filter="all">Tous les articles</button>"""
    
    # Ajouter les filtres par année
    for year in years[:8]:  # Limiter à 8 années
        if year != "Non daté":
            html += f'\n            <button class="filter-btn" data-filter="year-{year}">{year}</button>'
    
    # Ajouter les principales catégories
    for category, articles_in_cat in top_categories[:6]:  # Top 6 catégories
        clean_cat = re.sub(r'[^a-zA-Z0-9]', '-', category)
        html += f'\n            <button class="filter-btn" data-filter="cat-{clean_cat}">{category}</button>'
    
    html += """
        </div>
        
        <div class="articles-grid" id="articles-container">"""
    
    # Ajouter les articles avec ID unique pour chaque article
    for i, article in enumerate(articles[:200]):  # Limiter à 200 articles
        categories_html = ""
        for cat in article['categories'][:3]:  # Max 3 catégories par article
            categories_html += f'<span class="category-tag">{cat}</span>'
        
        # Créer les attributs de données pour le filtrage
        year_class = f"year-{article['year']}" if article['year'] != "Non daté" else "year-unknown"
        cat_classes = " ".join([f"cat-{re.sub(r'[^a-zA-Z0-9]', '-', cat)}" for cat in article['categories'][:3]])
        
        # Échapper les guillemets et caractères spéciaux pour les attributs data
        escaped_title = html_module.escape(article['title'] or 'Sans titre')
        escaped_content = html_module.escape((article['content_full'] or '')[:1000])  # Limiter pour les attributs
        escaped_author = html_module.escape(article['author'] or 'Anonyme')
        
        html += f"""
            <div class="article-card" 
                 data-year="{article['year']}" 
                 data-categories="{' '.join(article['categories'])}" 
                 data-author="{article['author']}" 
                 data-content="{article['title']} {article['content_excerpt']}" 
                 data-filter-classes="{year_class} {cat_classes}"
                 data-article-id="{i}">
                <h2 class="article-title" onclick="openArticle({i})">{article['title']}</h2>
                <div class="article-meta">
                    📅 {article['year']} • ✍️ {article['author']}
                </div>
                <div class="article-excerpt">
                    {article['content_excerpt']}
                </div>
                <div class="article-categories">
                    {categories_html}
                </div>
                <button class="read-more-btn" onclick="openArticle({i})">📖 Lire l'article complet</button>
            </div>"""
    
    html += """
        </div>
    </div>
    
    <!-- Modal pour afficher l'article complet -->
    <div id="articleModal" class="modal">
        <div class="modal-content">
            <div class="modal-header">
                <span class="close" onclick="closeModal()">&times;</span>
                <h2 class="modal-title" id="modalTitle"></h2>
                <div class="modal-meta" id="modalMeta"></div>
            </div>
            <div class="modal-body" id="modalBody">
            </div>
        </div>
    </div>
    
    <div class="footer">
        <p>🎵 Archives Wegofunk • Magazine Funk, Soul, Jazz & Latin (2006-2012)</p>
        <p>Généré le """ + datetime.now().strftime("%d/%m/%Y à %H:%M") + """</p>
        <p><small>✨ Archive consultable avec lecture complète des articles</small></p>
    </div>
    
    <script>
        // Données des articles pour le modal
        const articlesData = ["""
    
    # Ajouter les données JavaScript pour chaque article
    for i, article in enumerate(articles[:200]):
        # Échapper le contenu pour JavaScript
        title_js = json.dumps(article['title'])
        author_js = json.dumps(article['author'])
        year_js = json.dumps(article['year'])
        content_js = json.dumps(article['content_full'] or article['content_excerpt'])
        categories_js = json.dumps(article['categories'])
        
        html += f"""
            {{
                title: {title_js},
                author: {author_js},
                year: {year_js},
                content: {content_js},
                categories: {categories_js}
            }}{"," if i < min(len(articles), 200) - 1 else ""}"""
    
    html += """
        ];
        
        // Variables globales
        const searchInput = document.querySelector('.search-input');
        const articlesContainer = document.getElementById('articles-container');
        const articles = document.querySelectorAll('.article-card');
        const filterButtons = document.querySelectorAll('.filter-btn');
        const modal = document.getElementById('articleModal');
        
        let currentFilter = 'all';
        
        // Fonctions pour le modal
        function openArticle(articleId) {
            const article = articlesData[articleId];
            if (!article) return;
            
            document.getElementById('modalTitle').textContent = article.title;
            document.getElementById('modalMeta').innerHTML = `
                📅 ${article.year} • ✍️ ${article.author} • 
                🏷️ ${article.categories.slice(0, 3).join(', ')}
            `;
            
            // Formater le contenu avec des paragraphes
            const formattedContent = article.content
                .split('\\n')
                .filter(line => line.trim())
                .map(line => `<p>${line.trim()}</p>`)
                .join('');
            
            document.getElementById('modalBody').innerHTML = formattedContent || '<p>Contenu non disponible.</p>';
            
            modal.style.display = 'block';
            document.body.style.overflow = 'hidden';
        }
        
        function closeModal() {
            modal.style.display = 'none';
            document.body.style.overflow = 'auto';
        }
        
        // Fermer le modal en cliquant à l'extérieur
        window.onclick = function(event) {
            if (event.target === modal) {
                closeModal();
            }
        }
        
        // Fermer avec la touche Escape
        document.addEventListener('keydown', function(event) {
            if (event.key === 'Escape') {
                closeModal();
            }
        });
        
        // Recherche en temps réel
        searchInput.addEventListener('input', function() {
            const searchTerm = this.value.toLowerCase();
            filterArticles(searchTerm, currentFilter);
        });
        
        // Filtres par catégorie/année
        filterButtons.forEach(button => {
            button.addEventListener('click', function() {
                filterButtons.forEach(btn => btn.classList.remove('active'));
                this.classList.add('active');
                
                currentFilter = this.dataset.filter;
                const searchTerm = searchInput.value.toLowerCase();
                filterArticles(searchTerm, currentFilter);
            });
        });
        
        function filterArticles(searchTerm, filter) {
            articles.forEach(article => {
                const title = article.querySelector('.article-title').textContent.toLowerCase();
                const content = article.dataset.content.toLowerCase();
                const author = article.dataset.author.toLowerCase();
                const year = article.dataset.year;
                const filterClasses = article.dataset.filterClasses;
                
                const matchesSearch = searchTerm === '' || 
                    title.includes(searchTerm) || 
                    content.includes(searchTerm) || 
                    author.includes(searchTerm);
                
                const matchesFilter = filter === 'all' || filterClasses.includes(filter);
                
                if (matchesSearch && matchesFilter) {
                    article.style.display = 'block';
                } else {
                    article.style.display = 'none';
                }
            });
        }
        
        // Animation d'apparition progressive
        const observer = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    entry.target.style.opacity = '1';
                    entry.target.style.transform = 'translateY(0)';
                }
            });
        });
        
        articles.forEach(article => {
            article.style.opacity = '0';
            article.style.transform = 'translateY(20px)';
            article.style.transition = 'opacity 0.6s ease, transform 0.6s ease';
            observer.observe(article);
        });
    </script>
</body>
</html>"""
    
    return html

def main():
    """Fonction principale"""
    json_files = [
        'backup_15-09-2010_15-09-2024.json',
        'backup_23-02-2011_23-02-2011.json',
        'backup_20-06-2012_20-06-2012.json'
    ]
    
    output_file = generate_archive_html(json_files)
    
    print(f"\n🎉 Archive Wegofunk améliorée générée avec succès !")
    print(f"📁 Fichier : {output_file}")
    print(f"🌐 Ouvrez le fichier dans votre navigateur pour consulter l'archive")
    print(f"✨ Nouvelles fonctionnalités : Cliquez sur les titres pour lire les articles complets !")

if __name__ == "__main__":
    main()
