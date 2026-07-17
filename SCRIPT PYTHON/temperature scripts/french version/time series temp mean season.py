import xarray as xr
import matplotlib.pyplot as plt
import numpy as np
import os

# =============================================================================
# 1. CONFIGURATION GÉNÉRALE
# =============================================================================
dossier_travail = "C:/Users/33782/Documents/MARE/datasets"

# Coordonnées du point cible
lat_cible = 41.0
lon_cible = -11.0

annee_debut = 2000
annee_fin = 2024

profondeurs = ["0_494", "MLD", "250", "400", "600"]
seasons = ["Winter", "Spring", "Summer", "Fall"]

# Esthétique des courbes (identique aux courants pour l'uniformité)
couleurs = {
    "0_494": '#E74C3C', # Rouge (Surface)
    "MLD":   '#F39C12', # Orange (Mixed Layer Depth)
    "250":   '#8E44AD',  # Violet (Depth: 250 m)
    "400":   '#1ABC9C', # Bleu-Vert (Profondeur intermédiaire)
    "600":   '#2980B9'  # Bleu foncé (Océan profond)
}

labels = {
    "0_494": "Surface (0.494 m)",
    "MLD":   "Mixed Layer Depth (MLD)",
    "250":   "Depth: 250 m",
    "400":   "Depth: 400 m",
    "600":   "Depth: 600 m"
}


# Variable unique pour la chlorophylle
var_name = "mean_thetao"
titre_var = "Temperature"

# =============================================================================
# 2. BOUCLE DE TRACÉ DES GRAPHIQUES (Moyennes Totales)
# =============================================================================


for season in seasons:
    print(f"\n🚀 Génération du tracé pour la saison : {season}")
    plt.figure(figsize=(12, 6))
    
    # La fameuse ligne Zéro (utile ici pour montrer le plancher de chlorophylle)
    plt.axhline(0, color='black', linestyle='-', linewidth=1.5, alpha=0.8, zorder=1)
    
    toutes_valeurs_saison = []
    
    # --- LECTURE ET EXTRACTION DANS TES FICHIERS LOCAUX DE MOYENNES ---
    for prof in profondeurs:
        # On va chercher les fichiers bruts générés au tout début
        nom_fichier = os.path.join(dossier_travail, f"moyennes_temp_{prof}_{annee_debut}_{annee_fin}.nc")
        
        try:
            ds = xr.open_dataset(nom_fichier)
            
            # 1. SÉCURITÉ ABSOLUE : On verrouille le tri géographique et temporel
            ds = ds.sortby('latitude').sortby('longitude').sortby('year')
            
            # 2. EXTRACTION EN 2 TEMPS (Saison d'abord, puis point GPS)
            ds_saison = ds[var_name].sel(season=season)
            extraction_pixel = ds_saison.sel(
                latitude=lat_cible, 
                longitude=lon_cible, 
                method="nearest"
            )
            
            # 3. RÉCUPÉRATION DES ANNÉES ET VALEURS SOUDÉES
            annees_reelles = extraction_pixel['year'].values
            valeurs_temp = extraction_pixel.values
            
            # Tracé
            plt.plot(annees_reelles, valeurs_temp, linewidth=2, 
                     color=couleurs[prof], label=labels[prof], zorder=3)
            
            # Stockage pour le calibrage de l'axe Y
            valeurs_propres = valeurs_temp[~np.isnan(valeurs_temp)]
            toutes_valeurs_saison.extend(valeurs_propres)
            
            ds.close()
            
        except FileNotFoundError:
            print(f"  ⚠️ Fichier introuvable : moyennes_temp_{prof}_{annee_debut}_{annee_fin}.nc")
        except Exception as e:
            print(f"  ⚠️ Erreur inattendue pour {prof}m : {e}")

    # --- HABILLAGE DU GRAPHIQUE ---
    plt.title(f"Time Series of Seasonal Mean {titre_var}\nSeason: {season} | Point: [Lat {lat_cible}°N, Lon {abs(lon_cible)}°W]", fontsize=13, weight='bold', pad=15)
    plt.xlabel('Year', fontsize=12, weight='bold')
    # Unité corrigée : on passe en concentration
    plt.ylabel('Temperature (°C)', fontsize=12, weight='bold')
    
    plt.xticks(np.arange(annee_debut, annee_fin + 1), rotation=45)
    plt.grid(True, linestyle='--', alpha=0.5, zorder=0)
    
    # Calibrage dynamique de l'axe Y
    if toutes_valeurs_saison:
        max_y = np.max(toutes_valeurs_saison)
        marge = max_y * 0.1 if max_y > 0 else 0.1
        # L'échelle Y démarre un poil sous 0 pour bien voir la ligne de base, et monte jusqu'au maximum + marge
        plt.ylim(10, max_y + marge)
    
    plt.legend(bbox_to_anchor=(1.02, 1), loc='upper left', borderaxespad=0., fontsize=10)
    plt.tight_layout()
    
    # Sauvegarde (Le nom contient "Total" pour les différencier des anomalies)
    nom_sortie = os.path.join(dossier_travail, f"TimeSeries_Total_temp_{season}_{lat_cible}_{abs(lon_cible)}.png")
    plt.savefig(nom_sortie, dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"   => ✅ Graphique sauvegardé : TimeSeries_Total_temp_{season}_{lat_cible}_{abs(lon_cible)}.png")


