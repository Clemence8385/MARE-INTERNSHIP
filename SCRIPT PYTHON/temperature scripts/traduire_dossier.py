import os
from deep_translator import GoogleTranslator

def traduire_tous_les_scripts(dossier="."):
    # Initialiser le traducteur (Français vers Anglais)
    traducteur = GoogleTranslator(source='fr', target='en')
    
    # Récupérer le nom de ce script pour éviter qu'il ne s'auto-traduise
    nom_ce_script = os.path.basename(__file__)
    
    # Lister tous les éléments dans le dossier
    fichiers_trouves = os.listdir(dossier)
    compteur = 0
    
    print(f"🔍 Analyse du dossier en cours...\n" + "-"*30)
    
    for fichier in fichiers_trouves:
        # On cible uniquement les .py, on ignore ce script, et on ignore les "_en.py" existants
        if fichier.endswith(".py") and fichier != nom_ce_script and not fichier.endswith("_en.py"):
            compteur += 1
            chemin_source = os.path.join(dossier, fichier)
            nom_base, extension = os.path.splitext(fichier)
            chemin_cible = os.path.join(dossier, f"{nom_base}_en{extension}")
            
            print(f"⏳ Traitement de '{fichier}'...")
            
            try:
                with open(chemin_source, 'r', encoding='utf-8') as f_in, \
                     open(chemin_cible, 'w', encoding='utf-8') as f_out:
                    
                    for ligne in f_in:
                        if '#' in ligne:
                            # Séparation au niveau du premier '#'
                            parties = ligne.split('#', 1)
                            code = parties[0]
                            commentaire = parties[1].strip()
                            
                            if commentaire:
                                try:
                                    # Traduction du commentaire
                                    commentaire_traduit = traducteur.translate(commentaire)
                                    ligne = f"{code}# {commentaire_traduit}\n"
                                except Exception as e:
                                    print(f"  ⚠️ Erreur de traduction ligne ignorée : {e}")
                        
                        f_out.write(ligne)
                        
                print(f"  ✅ Sauvegardé sous : '{os.path.basename(chemin_cible)}'")
                
            except Exception as e:
                print(f"  ❌ Erreur avec le fichier '{fichier}' : {e}")
                
    print("-" * 30)
    if compteur == 0:
        print("🤷 Aucun fichier Python à traduire n'a été trouvé.")
    else:
        print(f"🎉 Terminé ! {compteur} fichier(s) traité(s) avec succès.")

# --- LANCEMENT DU SCRIPT
# --- LANCEMENT DU SCRIPT ---
chemin_dossier = "C:\\Users\\33782\\Documents\\MARE\\SCRIPT PYTHON\\temperature scripts"
traduire_tous_les_scripts(chemin_dossier)
