#!/usr/bin/env python3
"""
Convertisseur XML vers JSON pour les fichiers d'export WordPress
Ce script convertit un fichier XML d'export WordPress en format JSON
"""

import xml.etree.ElementTree as ET
import json
import sys
from datetime import datetime

def xml_to_dict(element):
    """
    Convertit récursivement un élément XML en dictionnaire Python
    """
    result = {}
    
    # Ajouter les attributs de l'élément
    if element.attrib:
        result['@attributes'] = element.attrib
    
    # Traiter le texte de l'élément
    if element.text and element.text.strip():
        if len(element) == 0:  # Élément feuille avec du texte
            return element.text.strip()
        else:
            result['#text'] = element.text.strip()
    
    # Traiter les éléments enfants
    children = {}
    for child in element:
        child_data = xml_to_dict(child)
        
        # Gérer les éléments avec le même nom (créer une liste)
        if child.tag in children:
            if not isinstance(children[child.tag], list):
                children[child.tag] = [children[child.tag]]
            children[child.tag].append(child_data)
        else:
            children[child.tag] = child_data
    
    if children:
        result.update(children)
    
    # Si result ne contient que du texte, retourner directement le texte
    if len(result) == 1 and '#text' in result:
        return result['#text']
    
    return result if result else None

def convert_xml_to_json(xml_file_path, json_file_path):
    """
    Convertit un fichier XML en fichier JSON
    """
    try:
        print(f"Lecture du fichier XML: {xml_file_path}")
        
        # Parser le fichier XML
        tree = ET.parse(xml_file_path)
        root = tree.getroot()
        
        print(f"Élément racine: {root.tag}")
        print("Conversion en cours...")
        
        # Convertir en dictionnaire
        data = {root.tag: xml_to_dict(root)}
        
        # Ajouter des métadonnées
        metadata = {
            "conversion_info": {
                "converted_at": datetime.now().isoformat(),
                "source_file": xml_file_path,
                "converter": "xml_to_json_converter.py"
            }
        }
        
        final_data = {
            "metadata": metadata,
            "data": data
        }
        
        print(f"Écriture du fichier JSON: {json_file_path}")
        
        # Écrire le fichier JSON
        with open(json_file_path, 'w', encoding='utf-8') as json_file:
            json.dump(final_data, json_file, ensure_ascii=False, indent=2)
        
        print(f"✅ Conversion terminée avec succès!")
        print(f"📁 Fichier JSON créé: {json_file_path}")
        
        # Afficher quelques statistiques
        with open(json_file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            print(f"📊 Taille du fichier JSON: {len(content)} caractères")
        
    except ET.ParseError as e:
        print(f"❌ Erreur lors du parsing XML: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Erreur: {e}")
        sys.exit(1)

def main():
    """
    Fonction principale
    """
    if len(sys.argv) != 3:
        print("Usage: python xml_to_json_converter.py <fichier_xml> <fichier_json>")
        print("Exemple: python xml_to_json_converter.py backup.xml backup.json")
        sys.exit(1)
    
    xml_file = sys.argv[1]
    json_file = sys.argv[2]
    
    convert_xml_to_json(xml_file, json_file)

if __name__ == "__main__":
    main()

